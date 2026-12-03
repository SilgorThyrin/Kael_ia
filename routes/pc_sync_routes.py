import os
from flask import jsonify, request
from scripts import controle_apps as ca


def _autorizado_pc() -> bool:
    token_cfg = os.environ.get("KAEL_PC_TOKEN", "").strip()
    if not token_cfg:
        return True
    token_req = (
        request.headers.get("X-Kael-Token")
        or request.args.get("token")
        or ((request.get_json(silent=True) or {}).get("token") if request.is_json else "")
        or ""
    ).strip()
    return token_req == token_cfg


def register_pc_sync_routes(app):
    @app.route("/pc/fila", methods=["GET"])
    def pc_obter_fila():
        if not _autorizado_pc():
            return jsonify({"ok": False, "erro": "Token inválido"}), 401
        pendentes = ca.listar_fila_pc(apenas_pendentes=True)
        return jsonify({"ok": True, "total": len(pendentes), "pendentes": pendentes}), 200

    @app.route("/pc/historico", methods=["GET"])
    def pc_obter_historico():
        if not _autorizado_pc():
            return jsonify({"ok": False, "erro": "Token inválido"}), 401
        todos = ca.listar_fila_pc(apenas_pendentes=False)
        return jsonify({"ok": True, "total": len(todos), "itens": todos[-15:]}), 200

    @app.route("/pc/resultado", methods=["POST"])
    def pc_registrar_resultado():
        if not _autorizado_pc():
            return jsonify({"ok": False, "erro": "Token inválido"}), 401
        dados = request.get_json(silent=True) or {}
        cmd_id = str(dados.get("id") or "").strip()
        status = str(dados.get("status") or "concluido").strip().lower()
        saida = str(dados.get("saida") or "").strip()
        erro = str(dados.get("erro") or "").strip()
        if not cmd_id:
            return jsonify({"ok": False, "erro": "Campo 'id' obrigatório."}), 400
        res = ca.registrar_resultado_pc(cmd_id, status=status, saida=saida, erro=erro)
        code = 200 if res.get("ok") else 404
        return jsonify(res), code
