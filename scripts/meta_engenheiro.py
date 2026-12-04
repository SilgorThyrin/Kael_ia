"""
Modo Meta-Engenheiro do Kael:
O Kael analisa seu próprio código e propõe melhorias autônomas,
lendo as chaves de API diretamente dos arquivos de configuração locais.
"""
from __future__ import annotations
import os
import sys
import json
import shutil
import subprocess
import requests
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent.parent
SANDBOX_DIR = BASE_DIR / "sandbox_meta"
APRENDIZADO_FILE = BASE_DIR / "data" / "aprendizado_kael.json"

def carregar_chaves_api():
    """Lê as chaves de API dos arquivos de configuração seguros do Kael."""
    # 1. Tentar .env
    env_file = BASE_DIR / ".env"
    if env_file.exists():
        try:
            from dotenv import load_dotenv
            load_dotenv(env_file)
            return os.getenv("KAEL_API_KEY"), os.getenv("KAEL_API_EXTERNA", "https://api.groq.com/openai/v1/chat/completions")
        except ImportError:
            pass # dotenv não instalado, segue para o próximo
    
    # 2. Tentar arquivos JSON de configuração
    for config_name in ["config.json", "config_apis.json"]:
        config_file = BASE_DIR / "config" / config_name
        if config_file.exists():
            try:
                with open(config_file, "r", encoding="utf-8") as f:
                    config = json.load(f)
                    # Tenta variações comuns de nomes de chave
                    api_key = config.get("api_key") or config.get("KAEL_API_KEY") or config.get("groq_api_key") or config.get("GROQ_API_KEY")
                    api_url = config.get("api_url") or config.get("KAEL_API_EXTERNA") or "https://api.groq.com/openai/v1/chat/completions"
                    if api_key:
                        return api_key, api_url
            except Exception:
                pass
                
    # 3. Fallback para variáveis de ambiente do sistema
    return os.getenv("KAEL_API_KEY"), os.getenv("KAEL_API_EXTERNA", "https://api.groq.com/openai/v1/chat/completions")

API_KEY, API_EXTERNA_URL = carregar_chaves_api()

def criar_sandbox() -> Path:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    sandbox = SANDBOX_DIR / f"meta_{timestamp}"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    shutil.copytree(BASE_DIR, sandbox, ignore=shutil.ignore_patterns(
        '__pycache__', '*.pyc', '.git', 'sandbox_meta', 'data/diario', 'data/media', '*.gguf'
    ))
    return sandbox

def analisar_codigo_com_ia_externa(modulo_alvo: str, objetivo: str) -> str:
    caminho_modulo = BASE_DIR / modulo_alvo
    if not caminho_modulo.exists():
        return json.dumps({"analise": f"Arquivo não encontrado: {modulo_alvo}", "patches": []})
    
    codigo_atual = caminho_modulo.read_text(encoding="utf-8")
    
    prompt = f"""Você é um engenheiro de software sênior analisando o código Python de um agente de IA autônomo.
MÓDULO: {modulo_alvo}
OBJETIVO: {objetivo}

CÓDIGO ATUAL:
```python
{codigo_atual[:4000]}
```

TAREFAS:
1. Identifique 1-2 pontos específicos de melhoria.
2. Escreva o BLOCO DE CÓDIGO EXATO a ser substituído.

RESPOSTA (formato JSON estrito):
{{
  "analise": "breve diagnóstico",
  "patches": [
    {{
      "descricao": "o que está sendo melhorado",
      "codigo_antes": "bloco exato do código atual",
      "codigo_depois": "bloco novo substituto"
    }}
  ]
}}
"""
    
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
        "response_format": {"type": "json_object"}
    }
    
    try:
        resp = requests.post(API_EXTERNA_URL, headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
        dados = resp.json()
        return dados["choices"][0]["message"]["content"]
    except requests.exceptions.HTTPError as e:
        return json.dumps({"analise": f"Erro HTTP da API (verifique a chave no config): {e.response.text}", "patches": []})
    except Exception as e:
        return json.dumps({"analise": f"Erro na IA externa: {e}", "patches": []})

def aplicar_patches_em_sandbox(sandbox: Path, modulo_alvo: str, patches_json: str) -> list:
    try:
        dados = json.loads(patches_json)
    except json.JSONDecodeError:
        return [{"status": "❌", "descricao": f"JSON inválido da API: {patches_json[:100]}"}]
    
    if "analise" in dados and "Erro" in dados["analise"]:
        return [{"status": "❌", "descricao": dados["analise"]}]

    patches = dados.get("patches", [])
    resultados = [{"status": "ℹ️", "descricao": f"Análise: {dados.get('analise', 'N/A')}"}]
    caminho_modulo = sandbox / modulo_alvo
    
    if not caminho_modulo.exists():
        return [{"status": "❌", "descricao": f"Módulo não existe no sandbox: {modulo_alvo}"}]
    
    codigo = caminho_modulo.read_text(encoding="utf-8")
    patches_aplicados = 0
    
    for patch in patches:
        antes = patch.get("codigo_antes", "").strip()
        depois = patch.get("codigo_depois", "").strip()
        
        if antes and antes in codigo:
            codigo = codigo.replace(antes, depois, 1)
            patches_aplicados += 1
            resultados.append({"status": "✅", "descricao": patch.get("descricao", "aplicado")})
        else:
            resultados.append({"status": "⚠️", "descricao": f"Não encontrado: {patch.get('descricao', '')}"})
    
    if patches_aplicados > 0:
        caminho_modulo.write_text(codigo, encoding="utf-8")
        try:
            subprocess.run([sys.executable, "-m", "py_compile", str(caminho_modulo)], check=True, capture_output=True, timeout=10)
            resultados.append({"status": "✅", "descricao": "Validação py_compile passou"})
        except subprocess.CalledProcessError as e:
            resultados.append({"status": "❌", "descricao": f"py_compile falhou: {e.stderr.decode()}"})
    
    return resultados

def registrar_aprendizado(modulo: str, objetivo: str, resultados: list, sucesso: bool):
    if APRENDIZADO_FILE.exists():
        try:
            dados = json.loads(APRENDIZADO_FILE.read_text(encoding="utf-8"))
        except:
            dados = {"historico_evolucao": []}
    else:
        dados = {"historico_evolucao": []}
    
    dados["historico_evolucao"].append({
        "timestamp": datetime.now().isoformat(),
        "tipo": "meta_engenheiro",
        "modulo": modulo,
        "objetivo": objetivo,
        "sucesso": sucesso,
        "resultados": resultados
    })
    APRENDIZADO_FILE.write_text(json.dumps(dados, indent=2, ensure_ascii=False), encoding="utf-8")

def meta_engenheiro(modulo_alvo: str, objetivo: str, modo_autonomo: bool = False) -> str:
    print(f"\n{'='*70}\n🧬 KAEL META-ENGENHEIRO INICIADO\n{'='*70}")
    print(f"🎯 Módulo: {modulo_alvo}\n📋 Objetivo: {objetivo}\n🔒 Autônomo: {'SIM' if modo_autonomo else 'NÃO'}")
    
    if not API_KEY:
        print("\n⚠️ AVISO: Nenhuma chave de API encontrada nos arquivos de configuração (.env, config.json, config_apis.json).")
        print("Verifique se o arquivo existe e contém a chave (ex: 'api_key' ou 'KAEL_API_KEY').\n")
        return "❌ Falha: Chave da API não encontrada."

    print("\n[1/4] Criando sandbox isolado...")
    sandbox = criar_sandbox()
    
    print("\n[2/4] IA Externa analisando o módulo...")
    sugestoes_json = analisar_codigo_com_ia_externa(modulo_alvo, objetivo)
    
    print("\n[3/4] Aplicando patches e validando...")
    resultados = aplicar_patches_em_sandbox(sandbox, modulo_alvo, sugestoes_json)
    
    sucesso = any("✅" in r.get("status", "") for r in resultados if isinstance(r, dict))
    
    print("\n📊 RESULTADOS:")
    for r in resultados:
        print(f"   {r.get('status')} {r.get('descricao')}")
    
    print(f"\n[4/4] Decisão final...")
    if not sucesso:
        registrar_aprendizado(modulo_alvo, objetivo, resultados, False)
        return "❌ Meta-engenharia falhou. Verifique os logs acima ou data/aprendizado_kael.json"
    
    if modo_autonomo:
        destino_real = BASE_DIR / modulo_alvo
        shutil.copy(sandbox / modulo_alvo, destino_real)
        registrar_aprendizado(modulo_alvo, objetivo, resultados, True)
        return f"✅ Melhoria aplicada com sucesso em {modulo_alvo}!"
    else:
        registrar_aprendizado(modulo_alvo, objetivo, resultados, "pendente")
        return f"💡 Sugestão pronta em: {sandbox / modulo_alvo}"

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Uso: python3 meta_engenheiro.py <modulo.py> <objetivo> [--autonomo]")
        sys.exit(1)
    print(meta_engenheiro(sys.argv[1], sys.argv[2], "--autonomo" in sys.argv))
