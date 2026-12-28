from pathlib import Path

f = Path("core/llama_fallback.py")
t = f.read_text(encoding="utf-8")

# 1. Mudar o endpoint de /completion para /v1/chat/completions
t = t.replace('f"{LLAMA_SERVER}/completion"', 'f"{LLAMA_SERVER}/v1/chat/completions"')

# 2. Ajustar o payload para usar o formato de chat correto e max_tokens maior
# Procuramos o bloco onde o payload é definido e o substituímos
old_payload = '''payload = {
        "prompt": prompt,
        "n_predict": max_tokens,
        "temperature": 0.7,
        "stop": ["</s>", "User:", "Assistente:"]
    }'''

new_payload = '''payload = {
        "model": "local",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 1024,
        "temperature": 0.7
    }'''

if old_payload in t:
    t = t.replace(old_payload, new_payload)
    print("✅ Payload atualizado para formato chat com max_tokens=1024")
else:
    # Fallback: substituição genérica se o formato exato variar
    t = t.replace('"n_predict": max_tokens', '"max_tokens": 1024')
    t = t.replace('"prompt": prompt', '"messages": [{"role": "user", "content": prompt}]')
    print("✅ Payload atualizado (modo genérico)")

f.write_text(t, encoding="utf-8")
print("✅ core/llama_fallback.py corrigido!")

# Verificar compilação
import py_compile
try:
    py_compile.compile(str(f), doraise=True)
    print("✅ Compilação OK!")
except Exception as e:
    print(f"❌ Erro de compilação: {e}")
