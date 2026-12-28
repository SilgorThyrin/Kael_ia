"""Plugin que reporta o resultado da última tarefa autônoma."""
import json
from pathlib import Path

REGISTRO = {"nome":"Resultado","versao":"1.0",
    "descricao":"Reporta o resultado da última tarefa autônoma",
    "comandos":["/resultado","/resultado_tarefa","/ultimo_resultado"],"autor":"Kael"}
METADATA = REGISTRO

F = Path(__file__).resolve().parent.parent / "data" / "ultimo_autonomo.json"

def handler(comando, args):
    if not F.exists():
        return "📭 Nenhuma tarefa autônoma registrada ainda."
    try:
        d = json.loads(F.read_text())
    except Exception as e:
        return f"❌ Erro ao ler resultado: {e}"
    status = d.get("status","?")
    emoji = "✅" if status == "concluido" else "❌"
    return (f"{emoji} **Última tarefa autônoma** ({status})\n"
            f"🎯 Objetivo: {d.get('objetivo','?')}\n"
            f"🔄 Iterações: {d.get('iteracoes','?')}\n"
            f"🕐 {d.get('timestamp','?')}\n\n"
            f"📄 Resultado:\n{d.get('resultado','(vazio)')}")
