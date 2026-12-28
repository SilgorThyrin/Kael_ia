"""Plugin de exemplo: clima simulado."""
import random

REGISTRO = {
    "nome": "Clima",
    "versao": "1.0",
    "descricao": "Mostra clima simulado (sem API externa)",
    "comandos": ["/clima", "/tempo"],
    "autor": "Kael"
}

def obter_clima(cidade: str = "São Paulo") -> dict:
    """Retorna clima simulado."""
    condicoes = ["☀️ Ensolarado", "⛅ Parcialmente nublado", "🌧️ Chuvoso", "⛈️ Tempestade", "🌤️ Limpo"]
    return {
        "cidade": cidade,
        "temperatura": random.randint(15, 35),
        "condicao": random.choice(condicoes),
        "umidade": random.randint(40, 90),
        "nota": "Dados simulados (plugin de exemplo)"
    }

def handler(comando: str, args: list) -> str:
    cidade = " ".join(args) if args else "São Paulo"
    clima = obter_clima(cidade)
    return (f"🌤️ **{clima['cidade']}**\n"
            f"🌡️ {clima['temperatura']}°C\n"
            f"{clima['condicao']}\n"
            f"💧 Umidade: {clima['umidade']}%\n"
            f"_{clima['nota']}_")
