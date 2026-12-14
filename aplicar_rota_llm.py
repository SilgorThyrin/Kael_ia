import os, shutil, time, py_compile, sys
SRC = "api_server.py"
os.makedirs("backups", exist_ok=True)
bak = f"backups/api_server_{int(time.time())}.bak"
shutil.copy2(SRC, bak)
code = open(SRC, encoding="utf-8").read()
if "/gerar_codigo_llm" in code:
    print("Ja aplicado. Nada alterado."); sys.exit(0)
anchor = next((l for l in code.splitlines() if l.startswith("if __name__")), None)
if not anchor:
    print("ERRO: ancora 'if __name__' nao encontrada. Nada alterado."); sys.exit(1)
ROTA = '''
@app.route('/gerar_codigo_llm', methods=['POST'])
def gerar_codigo_llm_endpoint():
    from flask import request, jsonify
    from core.gerador_dinamico import gerar_codigo_llm
    d = request.get_json(silent=True) or {}
    obj = d.get('objetivo', '').strip()
    if not obj:
        return jsonify({"sucesso": False, "erro": "objetivo obrigatorio"}), 400
    return jsonify(gerar_codigo_llm(obj, d.get('linguagem')))

'''
open(SRC, "w", encoding="utf-8").write(code.replace(anchor, ROTA + anchor, 1))
try:
    py_compile.compile(SRC, doraise=True)
    print(f"OK: rota adicionada. Backup: {bak}")
except py_compile.PyCompileError as e:
    shutil.copy2(bak, SRC)
    print(f"FALHOU compilacao - backup restaurado automaticamente.\n{e}"); sys.exit(1)
