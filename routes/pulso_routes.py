from flask import jsonify
from scripts.planejador_autonomo import gerar_pulso_proativo


def register_pulso_routes(app):
    @app.route("/kael/pulso", methods=["GET"])
    def kael_pulso():
        dados = gerar_pulso_proativo()
        return jsonify(dados), 200
