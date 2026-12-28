"""Plugin de exemplo: calculadora."""

REGISTRO = {
    "nome": "Calculadora",
    "versao": "1.0",
    "descricao": "Realiza cálculos matemáticos",
    "comandos": ["/calc", "/calcular"],
    "autor": "Kael"
}

def calcular(expressao: str) -> str:
    """Calcula uma expressão matemática simples."""
    try:
        # Sandbox: só permite números e operadores
        permitido = set("0123456789+-*/.() ")
        if not all(c in permitido for c in expressao):
            return "❌ Expressão inválida (caracteres não permitidos)"
        resultado = eval(expressao)
        return f"✅ {expressao} = {resultado}"
    except Exception as e:
        return f"❌ Erro: {e}"

def handler(comando: str, args: list) -> str:
    """Handler do plugin."""
    if not args:
        return "⚠️ Uso: /calc <expressão>\nExemplo: /calc 2+2*3"
    expressao = " ".join(args)
    return calcular(expressao)
