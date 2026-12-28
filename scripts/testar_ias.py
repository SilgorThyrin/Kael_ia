"""Diagnóstico Inteligente: Teste abrangente de modelos disponíveis na API."""
from __future__ import annotations
import os, sys, json, requests
from pathlib import Path
from datetime import datetime, timedelta

BASE_DIR = Path(__file__).resolve().parent.parent
ARQUIVO_FUNCIONAL = BASE_DIR / "data" / "api_funcional.json"
DIAS_PARA_RETESTE = 7
MAX_MODELOS_PARA_TESTAR = 20  # Aumente este número se quiser testar ainda mais

MODELOS_CONHECIDOS = {
    "openai": ["gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"],
    "groq": ["llama-3.3-70b-versatile", "llama-3.1-8b-instant", "mixtral-8x7b-32768", "gemma2-9b-it"],
    "deepseek": ["deepseek-chat", "deepseek-coder"],
    "openrouter": ["meta-llama/llama-3.3-70b-instruct:free", "google/gemini-2.0-flash-exp:free", "mistralai/mistral-7b-instruct:free"],
    "gemini": ["gemini-1.5-flash", "gemini-1.5-pro", "gemini-2.0-flash-exp"],
    "mistral": ["mistral-small-latest", "open-mistral-nemo", "mistral-large-latest"],
    "nvidia": ["meta/llama-3.3-70b-instruct", "google/gemma-2b", "mistralai/mixtral-8x7b-instruct-v0.1"]
}

def mascarar_chave(chave: str) -> str:
    return chave[:4] + "..." + chave[-4:] if chave and len(chave) >= 8 else "***"

def carregar_configuracoes() -> dict:
    chaves = {}
    config_raiz = BASE_DIR / "config_apis.json"
    if config_raiz.exists():
        try:
            with open(config_raiz, "r", encoding="utf-8") as f:
                config = json.load(f)
            providers = config.get("providers", {})
            for nome, dados in providers.items():
                if isinstance(dados, dict) and dados.get("api_key"):
                    chaves[nome] = {
                        "api_key": dados["api_key"],
                        "base_url": dados.get("base_url", ""),
                        "modelo_config": dados.get("model", "")
                    }
        except Exception as e:
            print(f"   ⚠️ Erro ao ler config_apis.json: {e}")
    return chaves

def buscar_modelos_da_api(provedor: str, api_key: str, base_url: str) -> list:
    url_base = base_url.rstrip("/")
    if url_base.endswith("/chat/completions"):
        url_base = url_base[:-len("/chat/completions")]
    
    url_modelos = f"{url_base}/models"
    headers = {"Authorization": f"Bearer {api_key}"}
    
    try:
        resp = requests.get(url_modelos, headers=headers, timeout=15)
        if resp.status_code == 200:
            dados = resp.json()
            # Retorna TODOS os modelos, apenas filtrando os obviamente inúteis para chat
            modelos = [m.get("id") for m in dados.get("data", []) if m.get("id")]
            return [m for m in modelos if not any(x in m.lower() for x in ["embedding", "whisper", "tts", "dall-e"])]
        elif resp.status_code == 401:
            return ["ERRO_401"]
        elif resp.status_code == 404:
            return ["ERRO_404"]
    except Exception:
        pass
    return []

def testar_modelo(url_chat: str, api_key: str, modelo: str) -> tuple[bool, str]:
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": modelo,
        "messages": [{"role": "user", "content": "Responda apenas: KAEL_OK"}],
        "temperature": 0.1,
        "max_tokens": 10
    }
    try:
        resp = requests.post(url_chat, headers=headers, json=payload, timeout=15)
        if resp.status_code == 200:
            dados = resp.json()
            texto = dados.get("choices", [{}])[0].get("message", {}).get("content", "")
            if "KAEL_OK" in texto:
                return True, "OK"
        return False, f"HTTP {resp.status_code}"
    except Exception as e:
        return False, f"Erro: {str(e)[:30]}"

def descobrir_e_testar():
    print("\n🔄 [1/2] Buscando configurações e modelos disponíveis na API...")
    chaves = carregar_configuracoes()
    if not chaves:
        print("   ❌ Nenhuma chave encontrada em config_apis.json.")
        return []

    funcionais = []
    for provedor, dados in chaves.items():
        api_key = dados["api_key"]
        base_url = dados["base_url"]
        modelo_config = dados["modelo_config"]
        url_chat = base_url.rstrip("/") + "/chat/completions"
        
        print(f"\n   🔍 Analisando provedor: {provedor.upper()}")
        print(f"      Chave: {mascarar_chave(api_key)}")
        
        modelos_para_testar = []
        if modelo_config:
            modelos_para_testar.append(modelo_config)
            
        print("      📡 Consultando lista de modelos ao vivo da API...")
        modelos_disponiveis = buscar_modelos_da_api(provedor, api_key, base_url)
        
        if "ERRO_401" in modelos_disponiveis:
            print("      ❌ Chave de API inválida ou expirada (HTTP 401). Atualize o config_apis.json.")
            continue
        elif "ERRO_404" in modelos_disponiveis or not modelos_disponiveis:
            print("      ⚠️ API recusou a lista. Ativando Catálogo de Resgate...")
            modelos_disponiveis = MODELOS_CONHECIDOS.get(provedor, [])
            
        # Pega o modelo config + os próximos N modelos da lista (sem limitar a 5)
        candidatos = [m for m in modelos_disponiveis if m != modelo_config][:MAX_MODELOS_PARA_TESTAR]
        modelos_para_testar.extend(candidatos)
        
        if not modelos_para_testar:
            print("      ⚠️ Nenhum modelo encontrado para testar.")
            continue

        print(f"      🧪 Testando {len(modelos_para_testar)} modelo(s) de chat (Limite: {MAX_MODELOS_PARA_TESTAR})...")
        encontrou = False
        for modelo in modelos_para_testar:
            sys.stdout.write(f"         • {modelo}... ")
            sys.stdout.flush()
            sucesso, motivo = testar_modelo(url_chat, api_key, modelo)
            if sucesso:
                print("✅ FUNCIONA!")
                funcionais.append({
                    "provedor": provedor,
                    "modelo": modelo,
                    "base_url": base_url,
                    "chave_mascarada": mascarar_chave(api_key),
                    "testado_em": datetime.now().isoformat()
                })
                encontrou = True
                break # Achou um que funciona, pula para o próximo provedor
            else:
                print(f"❌ ({motivo})")
                
        if not encontrou:
            print("      ⚠️ Nenhum modelo funcional encontrado para este provedor.")

    return funcionais

def salvar_resultados(funcionais: list):
    if not funcionais:
        print("\n   ❌ Nenhuma combinação funcional encontrada.")
        return

    ARQUIVO_FUNCIONAL.parent.mkdir(parents=True, exist_ok=True)
    historico = []
    if ARQUIVO_FUNCIONAL.exists():
        try:
            with open(ARQUIVO_FUNCIONAL, "r", encoding="utf-8") as f:
                dados_antigos = json.load(f)
                historico = dados_antigos.get("historico_testes", [])
        except Exception:
            pass

    historico.append({
        "data": datetime.now().isoformat(),
        "funcionais_encontrados": len(funcionais),
        "melhor_combinacao": funcionais[0]
    })
    historico = historico[-10:]

    dados_finais = {
        "melhor_combinacao": funcionais[0],
        "todas_funcionais": funcionais,
        "ultimo_teste_em": datetime.now().isoformat(),
        "historico_testes": historico
    }

    with open(ARQUIVO_FUNCIONAL, "w", encoding="utf-8") as f:
        json.dump(dados_finais, f, indent=2, ensure_ascii=False)

    print(f"\n   💾 Resultados salvos em: {ARQUIVO_FUNCIONAL}")
    if funcionais:
        print(f"   🏆 MELHOR COMBINAÇÃO: {funcionais[0]['provedor'].upper()} / {funcionais[0]['modelo']}")

def verificar_reteste_necessario() -> bool:
    if not ARQUIVO_FUNCIONAL.exists(): return True
    try:
        with open(ARQUIVO_FUNCIONAL, "r", encoding="utf-8") as f:
            dados = json.load(f)
        ultimo_teste = datetime.fromisoformat(dados.get("ultimo_teste_em", ""))
        return (datetime.now() - ultimo_teste).days >= DIAS_PARA_RETESTE
    except Exception:
        return True

def main():
    print("="*70)
    print(" 🩺 DIAGNÓSTICO INTELIGENTE: TESTE ABRANGENTE DE MODELOS")
    print("="*70)
    
    if not verificar_reteste_necessario():
        print("\n   ℹ️ Teste recente. Delete data/api_funcional.json para forçar.")
        return

    funcionais = descobrir_e_testar()
    salvar_resultados(funcionais)
    print("\n" + "="*70 + "\n")

if __name__ == "__main__":
    main()
