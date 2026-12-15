from pathlib import Path

arquivo = Path("api_server.py")
texto = arquivo.read_text(encoding="utf-8")

# 2.1: Adicionar import e injeção de skills no chat
trecho_antigo_chat = """        if hist:
            # Comprimir histórico baseado na relevância da mensagem atual
            hist_comprimido = comprimir_historico(hist, msg, max_mensagens=6)
            stats = estatisticas_compressao(hist, hist_comprimido)
            if stats["mensagens_removidas"] > 0:
                sys_prompt += f"\\n[Contexto comprimido: {stats['reducao_percentual']}% de redução]\\n"
            
            hist_text = "\\n".join([f"{h.get('role', 'user')}: {str(h.get('content', ''))[:220]}" for h in hist_comprimido])
            sys_prompt += f"\\n\\nHISTÓRICO RECENTE (otimizado):\\n{hist_text}\""""

trecho_novo_chat = """        if hist:
            # Comprimir histórico baseado na relevância da mensagem atual
            hist_comprimido = comprimir_historico(hist, msg, max_mensagens=6)
            stats = estatisticas_compressao(hist, hist_comprimido)
            if stats["mensagens_removidas"] > 0:
                sys_prompt += f"\\n[Contexto comprimido: {stats['reducao_percentual']}% de redução]\\n"
            
            hist_text = "\\n".join([f"{h.get('role', 'user')}: {str(h.get('content', ''))[:220]}" for h in hist_comprimido])
            sys_prompt += f"\\n\\nHISTÓRICO RECENTE (otimizado):\\n{hist_text}"
            
        # Injetar Skills Relevantes
        from core.skill_manager import get_skill_manager
        skills_relevantes = get_skill_manager().buscar_relevantes(msg)
        if skills_relevantes:
            skills_text = "\\n".join([f"- [{s['nome']}]: {s['instrucoes']}" for s in skills_relevantes])
            sys_prompt += f"\\n\\n⚡ SKILLS ATIVAS (siga estas regras):\\n{skills_text}\""""

if trecho_antigo_chat in texto:
    texto = texto.replace(trecho_antigo_chat, trecho_novo_chat)
    print("✅ Injeção de skills integrada ao chat")
else:
    print("⚠️ Trecho de chat não encontrado exatamente, pulando injeção automática (pode ser feito manualmente)")

# 2.2: Adicionar endpoint para ensinar skills
endpoint_skill = """
@app.route('/skill/ensinar', methods=['POST'])
def skill_ensinar():
    from flask import request, jsonify
    from core.skill_manager import get_skill_manager
    d = request.get_json(silent=True) or {}
    nome = d.get('nome', '').strip()
    keywords = d.get('palavras_chave', '').strip()
    instrucoes = d.get('instrucoes', '').strip()
    if not nome or not instrucoes:
        return jsonify({"sucesso": False, "erro": "nome e instrucoes obrigatorios"}), 400
    try:
        res = get_skill_manager().adicionar(nome, keywords, instrucoes)
        return jsonify(res)
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/skill/listar', methods=['GET'])
def skill_listar():
    from flask import jsonify
    from core.skill_manager import get_skill_manager
    try:
        return jsonify({"sucesso": True, "skills": get_skill_manager().listar()})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500
"""

if "/skill/ensinar" not in texto:
    idx = texto.find("if __name__")
    if idx != -1:
        texto = texto[:idx] + endpoint_skill + "\n" + texto[idx:]
        print("✅ Endpoints de skills adicionados")

arquivo.write_text(texto, encoding="utf-8")
