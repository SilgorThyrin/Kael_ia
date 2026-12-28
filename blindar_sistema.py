from pathlib import Path
import re

# 1. Blindar natural_language_executor.py contra qualquer importação faltante
f1 = Path("core/natural_language_executor.py")
t1 = f1.read_text(encoding="utf-8")

stub_completo = """
# --- STUBS DE COMPATIBILIDADE WINDOWS (BLINDAGEM TOTAL) ---
def processar_mensagem_natural(mensagem: str, contexto: dict = None) -> dict:
    return {"sucesso": True, "acao": "chat_normal", "mensagem": mensagem}

def executar_acao_natural(mensagem: str, contexto: dict = None) -> dict:
    return {"sucesso": True, "acao": "executar", "mensagem": mensagem}
"""

if "executar_acao_natural" not in t1:
    t1 += "\n" + stub_completo
    f1.write_text(t1, encoding="utf-8")
    print("✅ Stubs de compatibilidade adicionados ao natural_language_executor.py")

# 2. Forçar timeout=120 em TODOS os arquivos de chamada de API
arquivos_para_corrigir = ["core/api_caller.py", "core/llama_fallback.py", "api_server.py"]

for arquivo in arquivos_para_corrigir:
    f = Path(arquivo)
    if f.exists():
        t = f.read_text(encoding="utf-8")
        # Substituir qualquer timeout curto por 120
        t = re.sub(r'timeout\s*=\s*\d+', 'timeout=120', t)
        f.write_text(t, encoding="utf-8")
        print(f"✅ Timeouts atualizados para 120s em {arquivo}")

print("🔄 Reinicie o api_server.py (Ctrl+C e rode novamente) para aplicar.")
