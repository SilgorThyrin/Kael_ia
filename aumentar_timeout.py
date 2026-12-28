from pathlib import Path

# 1. Ajustar api_caller.py
f1 = Path("core/api_caller.py")
if f1.exists():
    t1 = f1.read_text(encoding="utf-8")
    # Substituir timeouts curtos por 120s
    t1 = t1.replace("timeout=25", "timeout=120")
    t1 = t1.replace("timeout=30", "timeout=120")
    f1.write_text(t1, encoding="utf-8")
    print("✅ api_caller.py: timeout aumentado para 120s")

# 2. Ajustar llama_fallback.py (se existir)
f2 = Path("core/llama_fallback.py")
if f2.exists():
    t2 = f2.read_text(encoding="utf-8")
    t2 = t2.replace("timeout=25", "timeout=120")
    t2 = t2.replace("timeout=30", "timeout=120")
    f2.write_text(t2, encoding="utf-8")
    print("✅ llama_fallback.py: timeout aumentado para 120s")

print("🔄 Reinicie o api_server.py (Ctrl+C e rode novamente) para aplicar as mudanças.")
