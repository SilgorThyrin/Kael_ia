"""Plugin de status do sistema."""

REGISTRO = {
    "nome": "Status",
    "versao": "1.0",
    "descricao": "Mostra status detalhado do sistema",
    "comandos": ["/status", "/sys"],
    "autor": "Kael"
}

def handler(comando: str, args: list) -> str:
    from core.resource_dashboard import get_status_completo, formatar_para_humano
    status = get_status_completo()
    return formatar_para_humano(status)
