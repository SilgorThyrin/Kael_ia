from pathlib import Path

arquivo = Path("api_server.py")
texto = arquivo.read_text(encoding="utf-8")

if "/memoria/" in texto:
    print("Endpoints já existem. Nada a fazer.")
    exit(0)

endpoints = """
# --- Memória Vetorial (TF-IDF + FTS5) ---
@app.route('/memoria/adicionar', methods=['POST'])
def memoria_adicionar():
    from flask import request, jsonify
    from core.memoria_vetorial import adicionar_memoria
    d = request.get_json(silent=True) or {}
    texto = d.get('texto', '').strip()
    if not texto:
        return jsonify({"sucesso": False, "erro": "texto obrigatorio"}), 400
    metadata = d.get('metadata', '')
    try:
        mid = adicionar_memoria(texto, metadata)
        return jsonify({"sucesso": True, "id": mid})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/memoria/buscar', methods=['POST'])
def memoria_buscar():
    from flask import request, jsonify
    from core.memoria_vetorial import buscar_memoria
    d = request.get_json(silent=True) or {}
    query = d.get('query', '').strip()
    if not query:
        return jsonify({"sucesso": False, "erro": "query obrigatoria"}), 400
    top_k = d.get('top_k', 5)
    try:
        resultados = buscar_memoria(query, top_k)
        return jsonify({"sucesso": True, "resultados": resultados})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/memoria/listar', methods=['GET'])
def memoria_listar():
    from flask import request, jsonify
    from core.memoria_vetorial import listar_memorias
    limite = request.args.get('limite', 20, type=int)
    try:
        return jsonify({"sucesso": True, "memorias": listar_memorias(limite)})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/memoria/remover', methods=['POST'])
def memoria_remover():
    from flask import request, jsonify
    from core.memoria_vetorial import get_memoria
    d = request.get_json(silent=True) or {}
    mid = d.get('id')
    if mid is None:
        return jsonify({"sucesso": False, "erro": "id obrigatorio"}), 400
    try:
        ok = get_memoria().remover(mid)
        return jsonify({"sucesso": ok})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

"""

# Inserir antes do if __name__
idx = texto.find("if __name__")
if idx == -1:
    print("ERRO: if __name__ não encontrado")
    exit(1)

texto = texto[:idx] + endpoints + texto[idx:]
arquivo.write_text(texto, encoding="utf-8")
print("✅ Endpoints de memória vetorial adicionados")
