"""Plugin de notas rápidas com subcomandos."""
import json
from pathlib import Path

REGISTRO = {
    "nome": "Notas",
    "versao": "2.0",
    "descricao": "Notas rápidas persistentes",
    "comandos": ["/nota", "/notas"],
    "autor": "Kael"
}
METADATA = REGISTRO

NOTAS_FILE = Path(__file__).resolve().parent.parent / "data" / "notas.json"

def _carregar():
    if NOTAS_FILE.exists():
        try:
            return json.loads(NOTAS_FILE.read_text())
        except Exception:
            pass
    return []

def _salvar(notas):
    NOTAS_FILE.parent.mkdir(parents=True, exist_ok=True)
    NOTAS_FILE.write_text(json.dumps(notas, indent=2, ensure_ascii=False))

def _listar():
    notas = _carregar()
    if not notas:
        return "📝 Nenhuma nota salva."
    return "📝 **Últimas notas:**\n" + "\n".join(f"  {i+1}. {n}" for i, n in enumerate(notas[-10:]))

def handler(comando: str, args: list) -> str:
    if not args:
        return _listar()
    sub = args[0].lower()

    if sub in ("add", "adicionar", "nova"):
        texto = " ".join(args[1:])
        if not texto:
            return "❌ Uso: /nota add <texto>"
        notas = _carregar(); notas.append(texto); _salvar(notas)
        return f"✅ Nota salva ({len(notas)} total):\n\"{texto}\""

    if sub in ("list", "listar", "ver"):
        return _listar()

    if sub in ("limpar", "clear", "apagar"):
        _salvar([])
        return "🗑️ Todas as notas apagadas"

    texto = " ".join(args)
    notas = _carregar(); notas.append(texto); _salvar(notas)
    return f"✅ Nota salva ({len(notas)} total):\n\"{texto}\""
