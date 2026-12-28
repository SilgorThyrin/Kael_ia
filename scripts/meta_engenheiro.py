"""Modo Meta-Engenheiro do Kael: Auto-aprimoramento com Fallback Automático de APIs."""
from __future__ import annotations
import os, sys, json, shutil, subprocess, requests
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent.parent
SANDBOX_DIR = BASE_DIR / "sandbox_meta"
APRENDIZADO_FILE = BASE_DIR / "data" / "aprendizado_kael.json"
API_FUNCIONAL_FILE = BASE_DIR / "data" / "api_funcional.json"

def obter_lista_apis_funcionais() -> list:
    """Retorna todas as APIs funcionais com chaves reais, ignorando case."""
    """Retorna todas as APIs funcionais com suas chaves reais, prontas para fallback."""
    if not API_FUNCIONAL_FILE.exists():
        return []
    try:
        with open(API_FUNCIONAL_FILE, "r", encoding="utf-8") as f:
            dados = json.load(f)
            todas = dados.get("todas_funcionais", [])
            
            # Enriquece a lista com a chave real do config_apis.json
            config_raiz = BASE_DIR / "config_apis.json"
            if config_raiz.exists():
                with open(config_raiz, "r", encoding="utf-8") as cf:
                    config = json.load(cf)
                    providers = config.get("providers", {})
                    for item in todas:
                        provedor = item.get("provedor")
                        if provedor in providers:
                            item["api_key"] = providers[provedor].get("api_key", "")
            return todas
    except Exception:
        return []

def criar_sandbox() -> Path:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    sandbox = SANDBOX_DIR / f"meta_{timestamp}"
    if sandbox.exists(): shutil.rmtree(sandbox)
    shutil.copytree(BASE_DIR, sandbox, ignore=shutil.ignore_patterns(
        '__pycache__', '*.pyc', '.git', 'sandbox_meta', 'data/diario', 'data/media', '*.gguf'
    ))
    return sandbox

def analisar_codigo_com_ia_externa(modulo_alvo: str, objetivo: str) -> str:
    caminho_modulo = BASE_DIR / modulo_alvo
    if not caminho_modulo.exists():
        return json.dumps({"analise": f"Arquivo não encontrado: {modulo_alvo}", "patches": []})
    
    apis_funcionais = obter_lista_apis_funcionais()
    if not apis_funcionais:
        return json.dumps({"analise": "Nenhuma API funcional encontrada. Rode testar_ias.py.", "patches": []})

    codigo_atual = caminho_modulo.read_text(encoding="utf-8")
    
    prompt = f"""Você é um engenheiro de software sênior.
MÓDULO: {modulo_alvo} | OBJETIVO: {objetivo}
CÓDIGO ATUAL:
```python
{codigo_atual[:4000]}
```
TAREFAS: 
1. Faça uma breve análise.
2. Forneça PELO MENOS UM bloco de código exato para substituir e melhorar o arquivo.
RESPOSTA (JSON estrito, sem markdown):
{{
  "analise": "breve diagnóstico",
  "patches": [
    {{
      "descricao": "o que muda",
      "codigo_antes": "bloco exato atual (2-5 linhas)",
      "codigo_depois": "bloco novo substituto"
    }}
  ]
}}"""

    ultimo_erro = "Nenhuma tentativa foi feita."
    
    # Tenta cada API funcional até uma dar certo (Fallback Automático)
    for api_cfg in apis_funcionais:
        api_key = api_cfg.get("api_key")
        base_url = api_cfg.get("base_url", "https://api.groq.com/openai/v1/chat/completions")
        modelo = api_cfg.get("modelo", "llama-3.3-70b-versatile")
        provedor = api_cfg.get("provedor", "desconhecido")
        
        if not api_key:
            continue
            
        url = base_url.rstrip("/") + "/chat/completions"
        print(f"   🔄 Tentando com: {provedor.upper()} ({modelo})...")
        
        try:
            resp = requests.post(url, headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                                 json={"model": modelo, "messages": [{"role": "user", "content": prompt}], 
                                       "temperature": 0.2, "max_tokens": 1500, "response_format": {"type": "json_object"}}, timeout=60)
            resp.raise_for_status()
            print(f"   ✅ Sucesso com {provedor.upper()}!")
            return resp.json()["choices"][0]["message"]["content"]
        except Exception as e:
            ultimo_erro = f"Falha em {provedor}: {str(e)[:60]}"
            print(f"   ⚠️ {ultimo_erro}. Tentando próximo provedor...")
            continue
            
    return json.dumps({"analise": f"Todas as APIs falharam. Último erro: {ultimo_erro}", "patches": []})

def aplicar_patches_em_sandbox(sandbox: Path, modulo_alvo: str, patches_json: str) -> list:
    try:
        clean_json = patches_json.strip()
        if clean_json.startswith("```"):
            clean_json = clean_json.split("```json", 1)[-1].split("```", 1)[0].strip()
        dados = json.loads(clean_json)
    except json.JSONDecodeError:
        return [{"status": "❌", "descricao": f"JSON inválido da IA. Resposta bruta: {patches_json[:200]}"}]
    
    resultados = [{"status": "🧠", "descricao": f"Análise da IA: {dados.get('analise', 'N/A')}"}]
    caminho_modulo = sandbox / modulo_alvo
    if not caminho_modulo.exists():
        return [{"status": "❌", "descricao": f"Módulo não existe no sandbox: {modulo_alvo}"}]
    
    codigo = caminho_modulo.read_text(encoding="utf-8")
    patches_raw = dados.get("patches", [])
    
    if not isinstance(patches_raw, list):
        resultados.append({"status": "⚠️", "descricao": f"Formato de patches inesperado: {type(patches_raw)}"})
        return resultados
    if not patches_raw:
        resultados.append({"status": "⚠️", "descricao": "A IA não sugeriu nenhum patch de código."})
        return resultados

    patches_aplicados = 0
    for i, patch in enumerate(patches_raw):
        if not isinstance(patch, dict):
            resultados.append({"status": "⚠️", "descricao": f"Patch {i+1} não é um dicionário: {type(patch)}"})
            continue
        
        antes = patch.get("codigo_antes", "").strip()
        depois = patch.get("codigo_depois", "").strip()
        descricao = patch.get("descricao", f"patch {i+1}")
        
        if antes and depois and antes in codigo:
            codigo = codigo.replace(antes, depois, 1)
            patches_aplicados += 1
            resultados.append({"status": "✅", "descricao": f"Aplicado: {descricao}"})
        else:
            resultados.append({"status": "⚠️", "descricao": f"Não encontrado: {descricao}"})
    
    if patches_aplicados > 0:
        caminho_modulo.write_text(codigo, encoding="utf-8")
        try:
            subprocess.run([sys.executable, "-m", "py_compile", str(caminho_modulo)], check=True, capture_output=True, timeout=10)
            resultados.append({"status": "✅", "descricao": "Validação py_compile passou com sucesso!"})
        except subprocess.CalledProcessError as e:
            resultados.append({"status": "❌", "descricao": f"py_compile falhou: {e.stderr.decode()}"})
    
    return resultados

def registrar_aprendizado(modulo: str, objetivo: str, resultados: list, sucesso: bool):
    dados = {"historico_evolucao": []}
    if APRENDIZADO_FILE.exists():
        try: dados = json.loads(APRENDIZADO_FILE.read_text(encoding="utf-8"))
        except: pass
    dados["historico_evolucao"].append({
        "timestamp": datetime.now().isoformat(), "tipo": "meta_engenheiro", "modulo": modulo,
        "objetivo": objetivo, "sucesso": sucesso, "resultados": resultados
    })
    APRENDIZADO_FILE.write_text(json.dumps(dados, indent=2, ensure_ascii=False), encoding="utf-8")

def meta_engenheiro(modulo_alvo: str, objetivo: str, modo_autonomo: bool = False) -> str:
    print(f"\n{'='*70}\n🧬 KAEL META-ENGENHEIRO INICIADO (Com Fallback Automático)\n{'='*70}")
    print(f"🎯 Módulo: {modulo_alvo}\n📋 Objetivo: {objetivo}\n🔒 Autônomo: {'SIM' if modo_autonomo else 'NÃO'}")
    
    print("\n[1/4] Criando sandbox isolado...")
    sandbox = criar_sandbox()
    
    print("\n[2/4] IA Externa analisando o módulo (com fallback)...")
    sugestoes_json = analisar_codigo_com_ia_externa(modulo_alvo, objetivo)
    
    print("\n[3/4] Aplicando patches e validando...")
    resultados = aplicar_patches_em_sandbox(sandbox, modulo_alvo, sugestoes_json)
    
    tem_sucesso = any("✅" in r.get("status", "") for r in resultados)
    tem_falha_critica = any("❌" in r.get("status", "") and "py_compile" in r.get("descricao", "") for r in resultados)
    sucesso = tem_sucesso and not tem_falha_critica
    
    print("\n📊 RESULTADOS:")
    for r in resultados:
        print(f"   {r.get('status')} {r.get('descricao')}")
    
    print(f"\n[4/4] Decisão final...")
    if not sucesso:
        registrar_aprendizado(modulo_alvo, objetivo, resultados, False)
        return "❌ Meta-engenharia falhou ou não gerou patches aplicáveis. Veja data/aprendizado_kael.json"
    
    if modo_autonomo:
        destino_real = BASE_DIR / modulo_alvo
        shutil.copy(sandbox / modulo_alvo, destino_real)
        registrar_aprendizado(modulo_alvo, objetivo, resultados, True)
        return f"✅ Melhoria aplicada com sucesso em {modulo_alvo}!"
    else:
        registrar_aprendizado(modulo_alvo, objetivo, resultados, "pendente")
        return f"💡 Sugestão pronta e validada em: {sandbox / modulo_alvo}\n   Para aplicar: cp {sandbox / modulo_alvo} {BASE_DIR / modulo_alvo}"

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Uso: python3 meta_engenheiro.py <modulo.py> <objetivo> [--autonomo]")
        sys.exit(1)
    print(meta_engenheiro(sys.argv[1], sys.argv[2], "--autonomo" in sys.argv))
