"""Plugin de informações do sistema Android/Termux."""
import subprocess
import json
from pathlib import Path

REGISTRO = {
    "nome": "Sistema",
    "versao": "2.0",
    "descricao": "Informações do sistema Android/Termux",
    "comandos": ["/sistema", "/system", "/info"],
    "autor": "Kael"
}
METADATA = REGISTRO

def _run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
        return r.stdout.strip()
    except Exception:
        return ""

def handler(comando: str, args: list) -> str:
    acao = args[0].lower() if args else "info"

    if acao in ("info", "status"):
        linhas = ["📊 **Informações do Sistema**", ""]
        bat = _run(["termux-battery-status"])
        if bat:
            try:
                b = json.loads(bat)
                linhas.append(f"🔋 Bateria: {b.get('percentage','?')}% ({b.get('status','?')})")
            except Exception:
                pass
        mem = _run(["free", "-h"])
        for l in mem.splitlines():
            if l.startswith("Mem:"):
                p = l.split()
                linhas.append(f"💾 RAM: {p[2]} usada / {p[1]} total")
        disco = _run(["df", "-h", str(Path.home())])
        dl = disco.splitlines()
        if len(dl) > 1:
            p = dl[-1].split()
            linhas.append(f"💽 Disco: {p[4]} usado ({p[2]} de {p[1]})")
        up = _run(["uptime", "-p"])
        if up:
            linhas.append(f"⏱️ {up}")
        return "\n".join(linhas)

    if acao == "processos":
        ps = _run(["ps"])
        return "📋 **Processos (top 15):**\n```\n" + "\n".join(ps.splitlines()[:15]) + "\n```"

    if acao == "rede":
        ip = _run(["ip", "addr", "show", "wlan0"])
        inet = [l.strip() for l in ip.splitlines() if "inet " in l]
        return "🌐 **Rede:**\n" + "\n".join(inet) if inet else "🌐 Sem IP em wlan0"

    return "❌ Uso: /sistema [info|processos|rede]"
