from pathlib import Path

f = Path("core/natural_language_executor.py")
t = f.read_text(encoding="utf-8")

# Substituir o stub falso por um que realmente chama o LLM local
stub_real = """
# --- STUBS DE COMPATIBILIDADE WINDOWS (CHAMADA REAL AO LLM) ---
def processar_mensagem_natural(mensagem: str, contexto: dict = None) -> dict:
    try:
        from core.api_caller import chamar_llm
        resp = chamar_llm([{"role": "user", "content": mensagem}])
        return {"sucesso": True, "resposta": resp}
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}

def executar_acao_natural(mensagem: str, contexto: dict = None) -> dict:
    try:
        from core.api_caller import chamar_llm
        resp = chamar_llm([{"role": "user", "content": f"Execute: {mensagem}"}])
        return {"sucesso": True, "resposta": resp}
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}
"""

# Remover o stub antigo e inserir o novo
import re
t = re.sub(r'# --- STUBS DE COMPATIBILIDADE WINDOWS.*?def executar_acao_natural.*?\n', stub_real, t, flags=re.DOTALL)

# Se não encontrou o padrão exato, apenas adiciona ao final (garantia)
if "def executar_acao_natural" not in t or "chamar_llm" not in t:
    # Remove o stub antigo simples primeiro
    t = re.sub(r'def processar_mensagem_natural.*?return \{.*?\n', '', t, flags=re.DOTALL)
    t = re.sub(r'def executar_acao_natural.*?return \{.*?\n', '', t, flags=re.DOTALL)
    t += "\n" + stub_real

f.write_text(t, encoding="utf-8")
print("✅ Stubs atualizados para chamar o LLM de verdade!")

# Verificar compilação
import py_compile
try:
    py_compile.compile(str(f), doraise=True)
    print("✅ Compilação OK!")
except Exception as e:
    print(f"❌ Erro de compilação: {e}")
