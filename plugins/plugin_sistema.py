"""Plugin de informações do sistema Android/Termux."""

import subprocess
import os

def executar_comando(cmd):
    """Executa comando e retorna saída."""
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=5)
        return result.stdout.strip()
    except:
        return "Erro"

def handler(plugin_nome, comando, args):
    """Mostra informações do sistema."""
    if not args or args[0].lower() in ['info', 'status']:
        resultado = "📊 **Informações do Sistema**\n\n"
        
        # Bateria
        bateria = executar_comando('termux-battery-status')
        if bateria:
            import json
            try:
                bat = json.loads(bateria)
                resultado += f"🔋 Bateria: {bat.get('percentage', '?')}%\n"
                resultado += f"   Status: {bat.get('status', '?')}\n"
            except:
                pass
        
        # Memória
        mem = executar_comando("free -h | grep Mem")
        if mem:
            resultado += f"💾 Memória: {mem}\n"
        
        # Disco
        disco = executar_comando("df -h /data/data/com.termux/files/home | tail -1")
        if disco:
            partes = disco.split()
            if len(partes) >= 5:
                resultado += f"💽 Disco: {partes[4]} usado ({partes[2]} de {partes[1]})\n"
        
        # Uptime
        uptime = executar_comando("uptime -p")
        if uptime:
            resultado += f"⏱️ Uptime: {uptime}\n"
        
        return resultado
    
    elif args[0].lower() == 'processos':
        procs = executar_comando("ps aux | head -15")
        return f"📋 **Processos (top 15):**\n```\n{procs}\n```"
    
    elif args[0].lower() == 'rede':
        rede = executar_comando("ip addr show wlan0 | grep inet")
        return f"🌐 **Rede:**\n{rede}"
    
    return "❌ Uso: /sistema [info|processos|rede]"

METADATA = {
    'nome': 'Sistema',
    'descricao': 'Informações do sistema Android/Termux',
    'comandos': ['/sistema', '/system', '/info'],
    'autor': 'Kael'
}
