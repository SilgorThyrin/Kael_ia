import py_compile
from pathlib import Path

p = Path("routes/chat_routes.py")
t = p.read_text(encoding="utf-8")

# 1. Adicionar função de warm-up após wake_up
old1 = '''    print("👁️ KAEL: Recebendo requisição /chat")
    if not kael_sleep_manager.wake_up():
        return jsonify({
            "sucesso": False,
            "erro": "Motor de IA indisponível. O Kael está tentando iniciar o modelo, tente novamente em 30 segundos."
        }), 503'''

new1 = '''    print("👁️ KAEL: Recebendo requisição /chat")
    if not kael_sleep_manager.wake_up():
        return jsonify({
            "sucesso": False,
            "erro": "Motor de IA indisponível. O Kael está tentando iniciar o modelo, tente novamente em 30 segundos."
        }), 503
    # Warm-up: garante que o modelo está pronto para responder (não só o servidor)
    import requests as _req_warmup
    try:
        _req_warmup.post("http://127.0.0.1:8080/v1/chat/completions",
            json={"model":"local","messages":[{"role":"user","content":"ping"}],"max_tokens":1},
            timeout=30)
    except Exception:
        pass  # se falhar, o fluxo normal vai lidar com isso'''

assert t.count(old1) == 1, f"warm-up: esperado 1, achei {t.count(old1)}"
t = t.replace(old1, new1, 1)

# 2. Adicionar retry na chamada ao LLM local (fallback)
old2 = '''            _payload_8080 = {
                "messages": payload_messages[-6:],
                "max_tokens": min(int(max_tokens or 512), 512),
                "temperature": float(temperature or 0.7),
            }
            _kael_set_etapa("consultando modelo 8080")
            response = requests.post("http://127.0.0.1:8080/v1/chat/completions", json=_payload_8080, timeout=25)
            response.raise_for_status()'''

new2 = '''            _payload_8080 = {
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

assert t.count(old2) == 1, f"retry: esperado 1, achei {t.count(old2)}"
t = t.replace(old2, new2, 1)

p.write_text(t, encoding="utf-8")
py_compile.compile(str(p), doraise=True)
print("PATCH_OK: warm-up + retry adicionados")
