from pathlib import Path

f = Path("api_server.py")
t = f.read_text(encoding="utf-8")

# Encontrar todas as ocorrências de @app.route('/gerar_cli'
import re
matches = list(re.finditer(r"@app\.route\(['\"]\/gerar_cli['\"].*?\n(?:.*?\n)*?def gerar_cli\(", t, re.IGNORECASE))

if len(matches) > 1:
    # Remover a segunda ocorrência (índice 1)
    second_match = matches[1]
    # Encontrar o fim da função (próximo @app.route ou fim do arquivo)
    next_route = re.search(r"\n@app\.route\(", t[second_match.end():])
    if next_route:
        end_pos = second_match.end() + next_route.start()
    else:
        end_pos = len(t)
    
    # Substituir a segunda ocorrência por um comentário
    t = t[:second_match.start()] + "\n# ROTA DUPLICADA REMOVIDA PARA EVITAR ASSERTIONERROR\n" + t[end_pos:]
    f.write_text(t, encoding="utf-8")
    print("✅ Segunda rota '/gerar_cli' removida com sucesso!")
else:
    print("⚠️ Apenas uma rota '/gerar_cli' encontrada. O erro pode vir de um import.")
