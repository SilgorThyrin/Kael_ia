"""Plugin de timer/contador."""
import time
from datetime import datetime

REGISTRO = {
    "nome": "Timer",
    "versao": "1.0",
    "descricao": "Cronômetro e timer",
    "comandos": ["/timer", "/cronometro", "/agora"],
    "autor": "Kael"
}

def handler(comando: str, args: list) -> str:
    if comando in ["/agora", "/hora"]:
        return f"🕐 **Agora:** {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
    
    if not args:
        return "⚠️ Uso:\n- `/agora` - mostra hora atual\n- `/timer <segundos>` - countdown"
    
    try:
        segundos = int(args[0])
        if segundos > 300:
            return "⚠️ Máximo 300 segundos (5 min)"
        
        inicio = time.time()
        time.sleep(segundos)
        decorrido = time.time() - inicio
        
        return f"⏱️ **Timer concluído!**\nTempo: {segundos}s\nInício: {datetime.fromtimestamp(inicio).strftime('%H:%M:%S')}\nFim: {datetime.now().strftime('%H:%M:%S')}"
    except ValueError:
        return "❌ Use um número válido de segundos"
