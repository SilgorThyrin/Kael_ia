from pathlib import Path

arquivo = Path("api_server.py")
texto = arquivo.read_text(encoding="utf-8")

# Encontrar o if __name__
idx_name = texto.find("if __name__")
if idx_name == -1:
    print("ERRO: 'if __name__' nao encontrado")
    exit(1)

# Encontrar o endpoint /gerar_cli (o ultimo adicionado)
idx_cli = texto.rfind("@app.route('/gerar_cli'")
if idx_cli == -1:
    print("ERRO: endpoint /gerar_cli nao encontrado")
    exit(1)

# Se o endpoint esta DEPOIS do if __name__, mover
if idx_cli > idx_name:
    # Extrair o endpoint completo (do @app.route ate o fim do bloco)
    # Pegar linhas a partir do endpoint
    linhas = texto.splitlines(keepends=True)
    
    # Encontrar linha do endpoint
    linha_cli = None
    for i, linha in enumerate(linhas):
        if "@app.route('/gerar_cli'" in linha:
            linha_cli = i
            break
    
    # Encontrar onde termina a funcao (proxima linha vazia + @app.route ou if __name__ ou fim)
    fim_cli = len(linhas)
    for i in range(linha_cli + 1, len(linhas)):
        stripped = linhas[i].strip()
        if stripped.startswith("@app.route") or stripped.startswith("if __name__") or stripped == "":
            # Verificar se a proxima linha tambem esta vazia (fim de bloco)
            if i + 1 < len(linhas) and linhas[i+1].strip() == "":
                fim_cli = i + 1
                break
            elif stripped.startswith("@app.route") or stripped.startswith("if __name__"):
                fim_cli = i
                break
    
    # Extrair o bloco do endpoint
    bloco_endpoint = "".join(linhas[linha_cli:fim_cli])
    
    # Remover o bloco da posicao atual
    novas_linhas = linhas[:linha_cli] + linhas[fim_cli:]
    
    # Inserir ANTES do if __name__
    idx_name_novo = None
    for i, linha in enumerate(novas_linhas):
        if "if __name__" in linha:
            idx_name_novo = i
            break
    
    if idx_name_novo:
        # Inserir 2 linhas antes do if __name__ (deixar espaco)
        novas_linhas.insert(idx_name_novo, "\n")
        novas_linhas.insert(idx_name_novo + 1, bloco_endpoint)
        novas_linhas.insert(idx_name_novo + 2, "\n")
    
    arquivo.write_text("".join(novas_linhas), encoding="utf-8")
    print(f"✅ Endpoint movido para antes do if __name__ (linha ~{idx_name_novo})")
else:
    print("Endpoint ja esta na posicao correta")
