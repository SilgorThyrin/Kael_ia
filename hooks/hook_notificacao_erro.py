"""Hook: Monitora logs do Kael e dispara notificações em caso de erros críticos."""
from __future__ import annotations
import subprocess
import re
import time
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent.parent
LOG_FILE = BASE_DIR / "kael_server.log"
ULTIMA_POSICAO_FILE = BASE_DIR / "data" / ".hook_notificacao_posicao"

PADROES_ERRO = [
    (r"CRITICAL", "🚨 CRÍTICO"),
    (r"ERROR", "❌ ERRO"),
    (r"Traceback", "💥 EXCEPTION"),
    (r"ConnectionRefusedError", "🔌 CONEXÃO RECUSADA"),
    (r"TimeoutError", "⏰ TIMEOUT"),
]

def ler_ultima_posicao() -> int:
    if ULTIMA_POSICAO_FILE.exists():
        try:
            return int(ULTIMA_POSICAO_FILE.read_text().strip())
        except:
            pass
    return 0

def salvar_posicao(posicao: int):
    ULTIMA_POSICAO_FILE.parent.mkdir(parents=True, exist_ok=True)
    ULTIMA_POSICAO_FILE.write_text(str(posicao))

def notificar(titulo: str, mensagem: str):
    try:
        subprocess.run([
            "termux-notification",
            "--title", titulo,
            "--content", mensagem[:200],
            "--priority", "high",
            "--led-color", "FF0000"
        ], check=False, timeout=5)
    except Exception:
        pass  # Falha silenciosa se termux-notification não disponível

def verificar_logs() -> list:
    if not LOG_FILE.exists():
        return []
    
    posicao = ler_ultima_posicao()
    erros_encontrados = []
    
    try:
        with open(LOG_FILE, 'r', encoding='utf-8', errors='ignore') as f:
            f.seek(posicao)
            novas_linhas = f.readlines()
            nova_posicao = f.tell()
        
        for linha in novas_linhas:
            for padrao, tipo in PADROES_ERRO:
                if re.search(padrao, linha, re.IGNORECASE):
                    erros_encontrados.append({
                        "tipo": tipo,
                        "linha": linha.strip()[:150],
                        "timestamp": datetime.now().isoformat()
                    })
                    break
        
        salvar_posicao(nova_posicao)
    except Exception:
        pass
    
    return erros_encontrados

def main():
    erros = verificar_logs()
    if not erros:
        print("✅ Nenhum erro crítico encontrado nos logs.")
        return
    
    print(f"⚠️ {len(erros)} erro(s) encontrado(s):\n")
    for erro in erros:
        print(f"  {erro['tipo']}: {erro['linha']}")
        notificar(f"Kael: {erro['tipo']}", erro['linha'])
    
    print(f"\n📱 Notificações enviadas para o dispositivo.")

if __name__ == "__main__":
    main()
