"""Loop ReAct do Kael: Pensar -> Agir (via executor seguro) -> Observar -> repetir.
Usa a API funcional com fallback. Registra tudo em aprendizado_kael.json."""
from __future__ import annotations
import sys, json, requests, time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "skills"))
from kael_executor import despachar

API_FUNC = BASE_DIR / "data" / "api_funcional.json"
CONFIG = BASE_DIR / "config_apis.json"

FERRAMENTAS = """Ferramentas disponíveis (responda SEMPRE em JSON):
- {"pensamento":"...","acao":{"tool":"ler_arquivo","args":{"caminho":"..."}}}
- {"pensamento":"...","acao":{"tool":"escrever_arquivo","args":{"caminho":"...","conteudo":"..."}}}
- {"pensamento":"...","acao":{"tool":"executar_python","args":{"caminho":"..."}}}
- {"pensamento":"...","acao":{"tool":"executar_comando","args":{"nome":"ls","args":["-la"]}}}
- Quando terminar: {"pensamento":"...","resposta_final":"..."}
Regras: só escreva dentro de ~/Projetos ou ~/Kael_ia. Nada de shell=True/eval/exec."""

def obter_apis() -> list:
    try:
        apis = json.loads(API_FUNC.read_text(encoding="utf-8")).get("todas_funcionais", [])
        providers = json.loads(CONFIG.read_text(encoding="utf-8")).get("providers", {})
        pl = {k.lower().strip(): v for k, v in providers.items()}
        for a in apis:
            p = a.get("provedor","").lower().strip()
            if p in pl: a["api_key"] = pl[p].get("api_key","")
        return [a for a in apis if a.get("api_key")]
    except Exception:
        return []

def pensar(objetivo: str, historico: list) -> dict:
    msgs = [{"role":"system","content":"Você é o Kael, agente autônomo. "+FERRAMENTAS},
            {"role":"user","content":f"OBJETIVO: {objetivo}\nHISTÓRICO:\n{json.dumps(historico[-6:], ensure_ascii=False)}\nPróximo passo (JSON):"}]
    for api in obter_apis():
        try:
            url = api["base_url"].rstrip("/") + "/chat/completions"
            r = requests.post(url, headers={"Authorization":f"Bearer {api['api_key']}","Content-Type":"application/json"},
                json={"model":api["modelo"],"messages":msgs,"temperature":0.1,"max_tokens":1200,
                      "response_format":{"type":"json_object"}}, timeout=60)
            r.raise_for_status()
            return json.loads(r.json()["choices"][0]["message"]["content"])
        except Exception:
            continue
    return {"resposta_final":"Todas as APIs falharam."}

def executar(objetivo: str, max_iter: int = 8) -> str:
    print(f"🤖 KAEL AUTÔNOMO | Objetivo: {objetivo}\n{'='*60}")
    historico = []
    for i in range(1, max_iter+1):
        if i > 1: time.sleep(4)
        passo = pensar(objetivo, historico)
        if "resposta_final" in passo:
            print(f"\n✅ CONCLUÍDO: {passo['resposta_final']}")
            return passo["resposta_final"]
        pensamento = passo.get("pensamento","")
        acao = passo.get("acao",{})
        print(f"\n[{i}] 💭 {pensamento}")
        print(f"    🔧 {acao.get('tool')} {str(acao.get('args',{}))[:80]}")
        resultado = despachar(acao.get("tool",""), acao.get("args",{}))
        print(f"    👁️ {resultado[:150]}")
        historico.append({"pensamento":pensamento,"acao":acao,"observacao":resultado})
    return "⚠️ Limite de iterações atingido."

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python3 agents/react_loop.py 'objetivo'"); sys.exit(1)
    executar(sys.argv[1])
