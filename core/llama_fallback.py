"""Fallback offline usando llama.cpp quando APIs falham."""
import subprocess
import json
from pathlib import Path

LLAMA_SERVER = "http://127.0.0.1:8080"
MODELO_LOCAL = Path.home() / "modelos" / "modelo_local.gguf"

def verificar_llama() -> dict:
    """Verifica se llama.cpp está rodando."""
    try:
        import requests
        r = requests.get(f"{LLAMA_SERVER}/health", timeout=2)
        if r.status_code == 200:
            return {"ativo": True, "porta": 8080}
        return {"ativo": False, "erro": "Servidor não respondeu"}
    except Exception as e:
        return {"ativo": False, "erro": str(e)}

def chamar_llama_local(prompt: str, max_tokens: int = 200) -> str | None:
    """Chama llama.cpp local como fallback."""
    status = verificar_llama()
    if not status["ativo"]:
        return None
    
    try:
        import requests
        payload = {
            "prompt": prompt,
            "n_predict": max_tokens,
            "temperature": 0.3,
            "stop": ["</s>", "User:", "Assistant:"]
        }
        r = requests.post(f"{LLAMA_SERVER}/completion", json=payload, timeout=30)
        if r.status_code == 200:
            return r.json().get("content", "").strip()
        return None
    except Exception:
        return None

def iniciar_llama_server(modelo: Path = None) -> dict:
    """Inicia o servidor llama.cpp (requer binário)."""
    modelo = modelo or MODELO_LOCAL
    if not modelo.exists():
        return {"sucesso": False, "erro": f"Modelo não encontrado: {modelo}"}
    
    try:
        # Tenta iniciar em background
        subprocess.Popen(
            ["llama-server", "-m", str(modelo), "--host", "127.0.0.1", "--port", "8080"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        return {"sucesso": True, "porta": 8080}
    except FileNotFoundError:
        return {"sucesso": False, "erro": "llama-server não encontrado no PATH"}

if __name__ == "__main__":
    print("=== Status llama.cpp ===")
    print(verificar_llama())
    print("\nModelo local:", "✅ Existe" if MODELO_LOCAL.exists() else "❌ Não encontrado")
