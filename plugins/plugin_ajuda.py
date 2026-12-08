"""Plugin de ajuda."""

REGISTRO = {
    "nome": "Ajuda",
    "versao": "1.0",
    "descricao": "Lista comandos disponíveis",
    "comandos": ["/ajuda", "/help"],
    "autor": "Kael"
}

def handler(comando: str, args: list) -> str:
    return """📚 **Comandos Disponíveis**

**Plugins:**
- `/calc <expressão>` - Calculadora
- `/clima [cidade]` - Clima simulado
- `/status` - Status do sistema
- `/ajuda` - Esta ajuda

**Sistema:**
- `/autonomo <tarefa>` - Modo autônomo
- `/gamebridge <tipo>` - Templates de jogos

**Conversação:**
- Digite normalmente para conversar
- O Kael detecta ações automaticamente"""
