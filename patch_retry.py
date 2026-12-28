import py_compile
from pathlib import Path

p = Path("routes/chat_routes.py")
t = p.read_text(encoding="utf-8")

# Adicionar retry na chamada ao LLM local
old = '''            _payload_8080 = {
                "messages": payload_messages[-6:],
                "max_tokens": min(int(max_tokens or 512), 512),
                "temperature": float(temperature or 0.7),
            }
            _kael_set_etapa("consultando modelo 8080")
            response = requests.post("http://127.0.0.1:8080/v1/chat/completions", json=_payload_8080, timeout=25)
            response.raise_for_status()'''

new = '''            _payload_8080 = {
                "messages": payload_messages[-6:],
                "max_tokens": min(int(max_tokens or 512), 512),
                "temperature": float(temperature or 0.7),
            }
            _kael_set_etapa("consultando modelo 8080")
            # Retry: se o motor acabou de acordar, pode não estar pronto
            _retry_8080 = 2
            for _attempt_8080 in range(_retry_8080):
                try:
                    response = requests.post("http://127.0.0.1:8080/v1/chat/completions", json=_payload_8080, timeout=25)
                    response.raise_for_status()
                    break
                except Exception as _exc_8080_retry:
                    if _attempt_8080 < _retry_8080 - 1:
                        import time as _time_retry
                        _time_retry.sleep(3)
                        kael_sleep_manager.wake_up()
                    else:
                        raise'''

n = t.count(old)
if n == 0:
    print("ERRO: texto não encontrado")
elif n > 1:
    print(f"ERRO: encontrado {n} vezes, esperado 1")
else:
    t = t.replace(old, new, 1)
    p.write_text(t, encoding="utf-8")
    py_compile.compile(str(p), doraise=True)
    print("PATCH_OK: retry adicionado na chamada ao modelo 8080")
