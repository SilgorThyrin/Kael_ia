"""Plugin de notas rápidas (persistente)."""
import json
from pathlib import Path

REGISTRO = {
    "nome": "Notas",
    "versao": "1.0",
    "descricao": "Salva e lista notas rápidas",
    "comandos": ["/nota", "/notas", "/lembrete"],
    "autor": "Kael"
}

NOTAS_FILE = Path(__file__).resolve().parent.parent / "data" / "notas.json"

def _carregar() -> list:
    if NOTAS_FILE.exists():
        try:
            return json.loads(NOTAS_FILE.read_text())
        except Exception:
            pass
    return []

def _salvar(notas: list):
    NOTAS_FILE.parent.mkdir(parents=True, exist_ok=True)
    NOTAS_FILE.write_text(json.dumps(notas, indent=2, ensure_ascii=False))

def handler(comando: str, args: list) -> str:
    if not args:
        notas = _carregar()
        if not notas:
            return "📝 Nenhuma nota salva.\nUse: `/nota <texto>` para criar"
        lista = "\n".join(f"  {i+1}. {n}" for i, n in enumerate(notas[-10:]))
        return f"📝 **Últimas notas:**\n{lista}"
    
    texto = " ".join(args)
    if texto.lower() in ["limpar", "clear"]:
        _salvar([])
        return "🗑️ Todas as notas apagadas"
    
    notas = _carregar()
    notas.append(texto)
    _salvar(notas)
    return f"✅ Nota salva ({len(notas)} total):\n\"{texto}\""
