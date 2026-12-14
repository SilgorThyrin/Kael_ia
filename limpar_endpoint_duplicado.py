import re
from pathlib import Path

arquivo = Path("api_server.py")
backup = Path("backups/api_server.py.pre_limpeza")
backup.parent.mkdir(exist_ok=True)
backup.write_text(arquivo.read_text(encoding="utf-8"), encoding="utf-8")

linhas = arquivo.read_text(encoding="utf-8").splitlines(keepends=True)

# Encontrar TODOS os endpoints /gerar_cli
indices = []
for i, linha in enumerate(linhas):
    if "@app.route('/gerar_cli'" in linha:
        indices.append(i)

print(f"Encontrados {len(indices)} endpoints /gerar_cli nas linhas: {[i+1 for i in indices]}")

if len(indices) < 2:
    print("Nada a remover.")
    exit(0)

# Vamos remover APENAS o primeiro (do índice 0 ao próximo endpoint)
inicio_remover = indices[0]

# Encontrar onde o primeiro termina (antes do próximo @app.route ou if __name__)
fim_remover = None
for i in range(indices[0] + 1, len(linhas)):
    # Se chegar no segundo endpoint /gerar_cli, parar antes dele
    if i in indices[1:]:
        fim_remover = i
        break
    # Ou se encontrar outro endpoint qualquer ou if __name__, parar antes
    if linhas[i].strip().startswith("@app.route") or "if __name__" in linhas[i]:
        fim_remover = i
        break

if fim_remover is None:
    fim_remover = len(linhas)

print(f"Removendo linhas {inicio_remover+1} até {fim_remover} (total: {fim_remover - inicio_remover} linhas)")

# Remover
novas_linhas = linhas[:inicio_remover] + linhas[fim_remover:]
arquivo.write_text("".join(novas_linhas), encoding="utf-8")

print(f"✅ Limpeza concluída. Backup em: {backup}")
print(f"Restam {len(indices) - 1} endpoint(s) /gerar_cli")
