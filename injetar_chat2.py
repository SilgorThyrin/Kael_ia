from pathlib import Path
import subprocess

p = Path("routes/chat_routes.py")
code = p.read_text(encoding="utf-8")

helpers = Path("data/_chat_helpers.txt").read_text(encoding="utf-8")
dispatch = Path("data/_chat_dispatch.txt").read_text(encoding="utf-8")

# 1. Injeta as funcoes auxiliares no topo (antes da primeira definicao)
if "_eh_intencao_de_codigo" not in code:
    linhas = code.split("\n")
    idx = 0
    for i, l in enumerate(linhas):
        if l.startswith("def ") or l.startswith("@app.") or l.startswith("app = "):
            idx = i
            break
    linhas.insert(idx, helpers.rstrip())
    code = "\n".join(linhas)
    print("✅ funcoes auxiliares injetadas")
else:
    print("ℹ️ funcoes auxiliares ja existem")

# 2. Substitui o dispatch (Thread + _ack) pelo bloco if/else
linhas = code.split("\n")
nova = []
i = 0
substituido = False
while i < len(linhas):
    linha = linhas[i]
    if ("_trab_react_bg, args=(user_message,)" in linha and ".start()" in linha):
        if (i + 1 < len(linhas)) and ("_ack = " in linhas[i+1]):
            nova.append(dispatch.rstrip())
            substituido = True
            i += 2
            continue
    nova.append(linha)
    i += 1

code = "\n".join(nova)
print("✅ dispatch substituido" if substituido else "⚠️ ancora do dispatch nao encontrada")

p.write_text(code, encoding="utf-8")

r = subprocess.run(["python3", "-m", "py_compile", "routes/chat_routes.py"], capture_output=True, text=True)
print("✅ compilacao OK" if r.returncode == 0 else "❌ ERRO: " + r.stderr)
