"""Dashboard de recursos do sistema - expõe status via HTTP."""
import json
from pathlib import Path
from datetime import datetime

# Reusa o watchdog existente
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills"))
from skill_watchdog import verificar_recursos

def get_status_completo() -> dict:
    """Retorna status completo do sistema."""
    recursos = verificar_recursos()
    
    # Adiciona informações extras
    status = {
        "timestamp": datetime.now().isoformat(),
        "sistema": {
            "hostname": Path("/proc/sys/kernel/hostname").read_text().strip() 
                       if Path("/proc/sys/kernel/hostname").exists() else "android",
            "python": sys.version.split()[0]
        },
        "recursos": recursos,
        "apis_configuradas": len(list((Path(__file__).resolve().parent.parent / "apis").glob("*.json"))) 
                             if (Path(__file__).resolve().parent.parent / "apis").exists() else 0,
        "cache_size": len(list((Path(__file__).resolve().parent.parent / "data" / "cache_llm").glob("*.json")))
                      if (Path(__file__).resolve().parent.parent / "data" / "cache_llm").exists() else 0
    }
    return status

def formatar_para_humano(status: dict) -> str:
    """Formata o status em texto legível para o chat."""
    r = status["recursos"]
    bateria = r["bateria"]["nivel"]
    ram = r["ram"]["percentual"]
    cpu = r["cpu"]["uso_aprox"]
    
    def emoji(percentual):
        if percentual < 50: return "🟢"
        if percentual < 80: return "🟡"
        return "🔴"
    
    linhas = [
        "📊 **Status do Sistema**",
        "",
        f"{emoji(bateria)} **Bateria:** {bateria}% ({r['bateria']['status']})",
        f"{emoji(ram)} **RAM:** {ram}% ({r['ram']['usada_mb']}/{r['ram']['total_mb']} MB)",
        f"{emoji(cpu)} **CPU:** {cpu}%",
        "",
        f"📦 **Cache LLM:** {status['cache_size']} entradas",
        f"🔌 **APIs configuradas:** {status['apis_configuradas']}",
        "",
        f"⚙️ **Pode executar tarefas pesadas:** {'✅ Sim' if r['pode_pesado'] else '❌ Não'}",
    ]
    
    if r["motivos"]:
        linhas.append(f"⚠️ **Motivos:** {'; '.join(r['motivos'])}")
    
    return "\n".join(linhas)

if __name__ == "__main__":
    status = get_status_completo()
    print(formatar_para_humano(status))
