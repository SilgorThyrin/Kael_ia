"""Cache de respostas LLM com TTL para evitar chamadas repetidas."""
import hashlib
import json
import time
from pathlib import Path

CACHE_DIR = Path(__file__).resolve().parent.parent / "data" / "cache_llm"
TTL_PADRAO = 300  # 5 minutos

def _chave_cache(messages: list, model: str = "") -> str:
    """Gera hash único para a requisição (apenas messages, sem model)."""
    texto = json.dumps({"messages": messages}, sort_keys=True)
    return hashlib.sha256(texto.encode()).hexdigest()

def buscar_cache(messages: list, model: str, ttl: int = TTL_PADRAO) -> str | None:
    """Busca resposta em cache. Retorna None se não existir ou expirou."""
    chave = _chave_cache(messages, model)
    arquivo = CACHE_DIR / f"{chave}.json"
    
    if not arquivo.exists():
        return None
    
    try:
        dados = json.loads(arquivo.read_text())
        if time.time() - dados["timestamp"] > ttl:
            arquivo.unlink()  # Expirou
            return None
        return dados["resposta"]
    except Exception:
        return None

def salvar_cache(messages: list, model: str, resposta: str, ttl: int = TTL_PADRAO):
    """Salva resposta no cache."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    chave = _chave_cache(messages, model)
    arquivo = CACHE_DIR / f"{chave}.json"
    
    dados = {
        "timestamp": time.time(),
        "ttl": ttl,
        "resposta": resposta
    }
    arquivo.write_text(json.dumps(dados, ensure_ascii=False))

def limpar_cache_expirado():
    """Remove entradas expiradas."""
    if not CACHE_DIR.exists():
        return 0
    removidos = 0
    agora = time.time()
    for arquivo in CACHE_DIR.glob("*.json"):
        try:
            dados = json.loads(arquivo.read_text())
            if agora - dados["timestamp"] > dados.get("ttl", TTL_PADRAO):
                arquivo.unlink()
                removidos += 1
        except Exception:
            arquivo.unlink()
            removidos += 1
    return removidos

if __name__ == "__main__":
    # Teste
    msgs = [{"role": "user", "content": "teste"}]
    print("Buscando cache...", buscar_cache(msgs, "test"))
    salvar_cache(msgs, "test", "resposta de teste")
    print("Após salvar:", buscar_cache(msgs, "test"))
    print("Cache expirado removido:", limpar_cache_expirado())
