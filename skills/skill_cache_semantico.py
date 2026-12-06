"""Skill: Cache semântico leve para evitar chamadas repetitivas à API."""
from __future__ import annotations
import json
import hashlib
from pathlib import Path
from datetime import datetime, timedelta

BASE_DIR = Path(__file__).resolve().parent.parent
CACHE_FILE = BASE_DIR / "data" / "cache_semantico.json"
TEMPO_EXPIRACAO_HORAS = 24

def _gerar_hash_semantico(texto: str) -> str:
    """Normaliza o texto e gera um hash para busca rápida."""
    texto_limpo = " ".join(texto.lower().split())
    return hashlib.md5(texto_limpo.encode('utf-8')).hexdigest()

def buscar_no_cache(pergunta: str) -> dict | None:
    """Busca resposta no cache. Retorna None se não existir ou estiver expirado."""
    if not CACHE_FILE.exists():
        return None
    
    try:
        with open(CACHE_FILE, 'r', encoding='utf-8') as f:
            cache = json.load(f)
    except Exception:
        return None

    hash_pergunta = _gerar_hash_semantico(pergunta)
    
    if hash_pergunta in cache:
        item = cache[hash_pergunta]
        # Verifica expiração
        criado_em = datetime.fromisoformat(item['criado_em'])
        if datetime.now() - criado_em < timedelta(hours=TEMPO_EXPIRACAO_HORAS):
            return {"resposta": item['resposta'], "origem": "cache"}
        else:
            del cache[hash_pergunta] # Remove expirado
            _salvar_cache(cache)
    
    return None

def salvar_no_cache(pergunta: str, resposta: str):
    """Salva uma nova interação no cache."""
    if not CACHE_FILE.exists():
        cache = {}
    else:
        try:
            with open(CACHE_FILE, 'r', encoding='utf-8') as f:
                cache = json.load(f)
        except Exception:
            cache = {}
    
    hash_pergunta = _gerar_hash_semantico(pergunta)
    cache[hash_pergunta] = {
        "pergunta": pergunta[:100], # Guarda apenas preview para debug
        "resposta": resposta,
        "criado_em": datetime.now().isoformat()
    }
    _salvar_cache(cache)

def _salvar_cache(cache: dict):
    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(CACHE_FILE, 'w', encoding='utf-8') as f:
        json.dump(cache, f, indent=2, ensure_ascii=False)

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Uso: python3 skills/skill_cache_semantico.py 'pergunta' ['resposta']")
        sys.exit(1)
    
    pergunta = sys.argv[1]
    if len(sys.argv) > 2:
        salvar_no_cache(pergunta, sys.argv[2])
        print("✅ Salvo no cache.")
    else:
        resultado = buscar_no_cache(pergunta)
        if resultado:
            print(f"🚀 HIT NO CACHE:\n{resultado['resposta']}")
        else:
            print("❌ MISS NO CACHE.")
