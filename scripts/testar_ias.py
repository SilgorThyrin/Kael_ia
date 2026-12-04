"""Diagnóstico Inteligente: Descobre automaticamente qual chave + modelo está funcionando."""
from __future__ import annotations
import os
import sys
import json
import requests
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent.parent
ARQUIVO_FUNCIONAL = BASE_DIR / "data" / "api_funcional.json"

def mascarar_chave(chave: str) -> str:
    if not chave or len(chave) < 8:
        return "***"
    return chave[:4] + "..." + chave[-4:]

def carregar_todas_as_chaves() -> dict:
    """Carrega todas as chaves do Cofre Oficial com a estrutura aninhada 'providers'."""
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

def testar_modelo(provedor: str, api_key: str, base_url: str, modelo: str) -> bool:
    """Testa uma combinação específica usando o padrão OpenAI-compatible."""
    if not base_url.endswith("/chat/completions"):
        # Garante que a URL termine corretamente para a rota de chat
        url = base_url.rstrip("/") + "/chat/completions"
    else:
        url = base_url

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": modelo,
        "messages": [{"role": "user", "content": "Responda apenas: KAEL_OK"}],
        "temperature": 0.1,
        "max_tokens": 10
    }
    
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=15)
        if resp.status_code == 200:
            dados = resp.json()
            texto = dados.get("choices", [{}])[0].get("message", {}).get("content", "")
            if "KAEL_OK" in texto:
                return True
        return False
    except Exception:
        return False

def testar_ia_local():
    print("\n🔄 [1/3] Testando IA LOCAL (Motor / API Server)...")
    portas = [8000, 8080, 11434]
    for porta in portas:
        try:
            url = f"http://127.0.0.1:{porta}/health" if porta == 8000 else f"http://127.0.0.1:{porta}/v1/models"
            resp = requests.get(url, timeout=3)
            if resp.status_code in [200, 404]:
                print(f"   ✅ Servidor local na porta {porta}.")
                return True
        except requests.exceptions.ConnectionError:
            continue
    print("   ⚠️ Motor dormindo (normal para economizar RAM).")
    return False

def descobrir_combinacoes_funcionais():
    print("\n🔄 [2/3] Descobrindo combinações CHAVE + MODELO funcionais...")
    chaves = carregar_todas_as_chaves()
    
    if not chaves:
        print("   ❌ Nenhuma chave encontrada no Cofre Oficial (config_apis.json).")
        return []
    
    print(f"   📂 Provedores encontrados: {len(chaves)}")
    for nome, dados in chaves.items():
        print(f"      - {nome}: {mascarar_chave(dados['api_key'])} (Modelo config: {dados['modelo_config']})")
    
    funcionais = []
    
    # Lista de modelos de fallback caso o modelo da config falhe
    modelos_fallback = {
        "groq": ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"],
        "openai": ["gpt-4o-mini", "gpt-3.5-turbo"],
        "openrouter": ["meta-llama/llama-3.3-70b-instruct:free", "google/gemma-2-9b-it:free"],
        "gemini": ["gemini-1.5-flash", "gemini-1.5-pro"],
        "deepseek": ["deepseek-chat", "deepseek-coder"],
        "mistral": ["mistral-small-latest", "open-mistral-nemo"]
    }
    
    for provedor, dados in chaves.items():
        api_key = dados["api_key"]
        base_url = dados["base_url"]
        modelo_config = dados["modelo_config"]
        
        # Testa primeiro o modelo configurado
        modelos_para_testar = [modelo_config]
        if provedor in modelos_fallback:
            modelos_para_testar.extend(modelos_fallback[provedor])
        
        print(f"\n   🔍 Testando {provedor.upper()}...")
        encontrou = False
        
        for modelo in modelos_para_testar:
            if not modelo:
                continue
            sys.stdout.write(f"      • {modelo}... ")
            sys.stdout.flush()
            
            if testar_modelo(provedor, api_key, base_url, modelo):
                print("✅ FUNCIONA!")
                funcionais.append({
                    "provedor": provedor,
                    "modelo": modelo,
                    "base_url": base_url,
                    "chave_mascarada": mascarar_chave(api_key),
                    "testado_em": datetime.now().isoformat()
                })
                encontrou = True
                break # Se funcionou com um, não precisa testar os outros do mesmo provedor
            else:
                print("❌")
                
        if not encontrou:
            print(f"   ⚠️ Nenhuma combinação funcional para {provedor.upper()}.")
    
    return funcionais

def salvar_melhor_combinacao(funcionais: list):
    if not funcionais:
        return
    
    ARQUIVO_FUNCIONAL.parent.mkdir(parents=True, exist_ok=True)
    melhor = funcionais[0]
    
    dados = {
        "melhor_combinacao": melhor,
        "todas_funcionais": funcionais,
        "atualizado_em": datetime.now().isoformat()
    }
    
    with open(ARQUIVO_FUNCIONAL, "w", encoding="utf-8") as f:
        json.dump(dados, f, indent=2, ensure_ascii=False)
    
    print(f"\n   💾 Combinação vencedora salva em: {ARQUIVO_FUNCIONAL}")

def main():
    print("="*70)
    print(" 🩺 DIAGNÓSTICO INTELIGENTE: AUTO-DESCOBERTA DE IAs FUNCIONAIS")
    print("="*70)
    
    local_ok = testar_ia_local()
    funcionais = descobrir_combinacoes_funcionais()
    
    print("\n" + "="*70)
    print(" 📊 RELATÓRIO FINAL:")
    print(f"   - IA Local: {'✅ ONLINE' if local_ok else '⚠️ DORMINDO'}")
    print(f"   - Combinações funcionais encontradas: {len(funcionais)}")
    
    if funcionais:
        print("\n   🏆 MELHOR COMBINAÇÃO (será usada automaticamente pelo Kael):")
        melhor = funcionais[0]
        print(f"      Provedor: {melhor['provedor'].upper()}")
        print(f"      Modelo:   {melhor['modelo']}")
        print(f"      Chave:    {melhor['chave_mascarada']}")
        salvar_melhor_combinacao(funcionais)
    else:
        print("\n   ❌ Nenhuma combinação funcional encontrada.")
        print("      Verifique se as chaves em config_apis.json estão corretas e sem espaços extras.")
    
    print("="*70 + "\n")

if __name__ == "__main__":
    main()
