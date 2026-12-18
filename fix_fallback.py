import json
from pathlib import Path

f = Path("core/fallback_manager.py")
t = f.read_text(encoding="utf-8")

# 1. Atualizar MODELOS_FALLBACK com os validados no teste
novos_modelos = '''MODELOS_FALLBACK = {
    "groq": ["qwen/qwen3.8-27b", "openai/gpt-oss-120b", "openai/gpt-oss-20b", "allam-2-7b"],
    "gemini": ["models/gemini-3.5-flash-lite", "models/gemini-4-hydrogen", "models/gemini-flash-lite-latest", "models/gemini-3-flash-preview"],
    "nvidia": ["qwen/qwen4-35b-a3b", "nvidia/nemotron-3.5-lightning-30b-a3b", "minimaxai/minimax-m3.1-flash", "moonshotai/kimi-k3.1-pro"],
}'''

# Encontrar e substituir o bloco antigo
import re
old_modelos = re.search(r'MODELOS_FALLBACK = \{.*?\}', t, re.DOTALL)
if old_modelos:
    t = t[:old_modelos.start()] + novos_modelos + t[old_modelos.end():]
    print("✅ MODELOS_FALLBACK atualizado com modelos validados")

# 2. Padronizar BASE_URLS para usar endpoint OpenAI-compatível (que funcionou no teste)
t = t.replace(
    '"gemini": "https://generativelanguage.googleapis.com/v1beta"',
    '"gemini": "https://generativelanguage.googleapis.com/v1beta/openai"'
)
print("✅ BASE_URLS padronizado para OpenAI-compat")

# 3. Simplificar _chamar_gemini para usar o mesmo endpoint OpenAI-compat (evita erro de payload)
# Substituir a função inteira por uma que usa _chamar_openai_compat
old_gemini_func = re.search(r'def _chamar_gemini\(.*?\n(?:.*?\n)*?return res\.json\(\)', t, re.DOTALL)
if old_gemini_func:
    nova_gemini_func = '''def _chamar_gemini(api_key, modelo, messages, timeout=15):
    """Chama Gemini via endpoint OpenAI-compatível (validado no teste)."""
    return _chamar_openai_compat(api_key, BASE_URLS["gemini"], modelo, messages, timeout)'''
    t = t[:old_gemini_func.start()] + nova_gemini_func + t[old_gemini_func.end():]
    print("✅ _chamar_gemini simplificado para OpenAI-compat")

f.write_text(t, encoding="utf-8")

# 4. Verificar compilação
import py_compile
try:
    py_compile.compile(str(f), doraise=True)
    print("✅ fallback_manager.py compilado com sucesso!")
except py_compile.PyCompileError as e:
    print(f"❌ Erro de compilação: {e}")
