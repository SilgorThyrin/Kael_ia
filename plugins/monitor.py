"""Plugin de monitoramento de sistema em tempo real."""

import os
import time
import psutil
from datetime import datetime

def monitor_cpu() -> dict:
    """Monitora uso de CPU."""
    try:
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_count = psutil.cpu_count()
        cpu_freq = psutil.cpu_freq()
        
        return {
            "uso_percent": cpu_percent,
            "nucleos": cpu_count,
            "frequencia_mhz": round(cpu_freq.current) if cpu_freq else None,
            "status": "normal" if cpu_percent < 70 else "alto" if cpu_percent < 90 else "crítico"
        }
    except Exception as e:
        return {"erro": str(e)}

def monitor_memoria() -> dict:
    """Monitora uso de memória RAM."""
    try:
        mem = psutil.virtual_memory()
        return {
            "total_gb": round(mem.total / (1024**3), 2),
            "usada_gb": round(mem.used / (1024**3), 2),
            "disponivel_gb": round(mem.available / (1024**3), 2),
            "percentual": mem.percent,
            "status": "normal" if mem.percent < 70 else "alto" if mem.percent < 90 else "crítico"
        }
    except Exception as e:
        return {"erro": str(e)}

def monitor_disco(caminho: str = "/") -> dict:
    """Monitora uso de disco."""
    try:
        disco = psutil.disk_usage(caminho)
        return {
            "total_gb": round(disco.total / (1024**3), 2),
            "usada_gb": round(disco.used / (1024**3), 2),
            "livre_gb": round(disco.free / (1024**3), 2),
            "percentual": disco.percent,
            "status": "normal" if disco.percent < 80 else "alto" if disco.percent < 95 else "crítico"
        }
    except Exception as e:
        return {"erro": str(e)}

def monitor_processos() -> dict:
    """Lista processos mais pesados."""
    try:
        processos = []
        for proc in psutil.process_iter(['pid', 'name', 'memory_percent', 'cpu_percent']):
            try:
                processos.append(proc.info)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        
        # Ordena por uso de memória
        processos.sort(key=lambda p: p.get('memory_percent', 0) or 0, reverse=True)
        
        return {
            "total": len(processos),
            "top_5": processos[:5]
        }
    except Exception as e:
        return {"erro": str(e)}

def monitor_completo() -> str:
    """Monitoramento completo do sistema."""
    cpu = monitor_cpu()
    mem = monitor_memoria()
    disco = monitor_disco()
    proc = monitor_processos()
    
    resultado = [
        f"📊 **Monitor do Sistema** ({datetime.now().strftime('%H:%M:%S')})",
        "",
        "**CPU:**"
    ]
    
    if "erro" not in cpu:
        resultado.append(f"  • Uso: {cpu['uso_percent']}% ({cpu['status']})")
        resultado.append(f"  • Núcleos: {cpu['nucleos']}")
        if cpu.get('frequencia_mhz'):
            resultado.append(f"  • Frequência: {cpu['frequencia_mhz']} MHz")
    else:
        resultado.append(f"  ❌ {cpu['erro']}")
    
    resultado.append("\n**Memória RAM:**")
    if "erro" not in mem:
        resultado.append(f"  • Uso: {mem['percentual']}% ({mem['status']})")
        resultado.append(f"  • Total: {mem['total_gb']} GB")
        resultado.append(f"  • Usada: {mem['usada_gb']} GB")
        resultado.append(f"  • Disponível: {mem['disponivel_gb']} GB")
    else:
        resultado.append(f"  ❌ {mem['erro']}")
    
    resultado.append("\n**Disco:**")
    if "erro" not in disco:
        resultado.append(f"  • Uso: {disco['percentual']}% ({disco['status']})")
        resultado.append(f"  • Total: {disco['total_gb']} GB")
        resultado.append(f"  • Usado: {disco['usada_gb']} GB")
        resultado.append(f"  • Livre: {disco['livre_gb']} GB")
    else:
        resultado.append(f"  ❌ {disco['erro']}")
    
    resultado.append("\n**Processos:**")
    if "erro" not in proc:
        resultado.append(f"  • Total: {proc['total']}")
        resultado.append("  • Top 5 (por memória):")
        for p in proc['top_5']:
            resultado.append(f"    - {p['name']} (PID {p['pid']}): {p.get('memory_percent', 0):.1f}% RAM")
    else:
        resultado.append(f"  ❌ {proc['erro']}")
    
    return "\n".join(resultado)

# Registra comandos
COMANDOS = {
    "/monitor": "Monitoramento completo do sistema",
    "/cpu": "Monitora CPU",
    "/memoria": "Monitora memória RAM",
    "/disco": "Monitora disco",
    "/processos": "Lista processos mais pesados"
}

def executar(comando: str, args: list) -> str:
    if comando == "/monitor":
        return monitor_completo()
    elif comando == "/cpu":
        resultado = monitor_cpu()
        if "erro" in resultado:
            return f"❌ {resultado['erro']}"
        return f"CPU: {resultado['uso_percent']}% ({resultado['status']})"
    elif comando == "/memoria":
        resultado = monitor_memoria()
        if "erro" in resultado:
            return f"❌ {resultado['erro']}"
        return f"Memória: {resultado['percentual']}% ({resultado['disponivel_gb']} GB livre)"
    elif comando == "/disco":
        caminho = args[0] if args else "/"
        resultado = monitor_disco(caminho)
        if "erro" in resultado:
            return f"❌ {resultado['erro']}"
        return f"Disco: {resultado['percentual']}% ({resultado['livre_gb']} GB livre)"
    elif comando == "/processos":
        resultado = monitor_processos()
        if "erro" in resultado:
            return f"❌ {resultado['erro']}"
        resposta = [f"Processos: {resultado['total']}"]
        resposta.append("\nTop 5:")
        for p in resultado['top_5']:
            resposta.append(f"  {p['name']}: {p.get('memory_percent', 0):.1f}% RAM")
        return "\n".join(resposta)
    
    return "❌ Comando desconhecido"
