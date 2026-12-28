"""Plugin para gerenciar secrets via chat."""
from core.secrets_vault import vault

REGISTRO = {
    "nome": "Secrets Manager",
    "versao": "1.0",
    "descricao": "Gerencia chaves API e secrets de forma segura",
    "comandos": ["/secret", "/secrets", "/api_key", "/chave"],
    "autor": "Kael"
}

def handler(comando: str, args: list) -> str:
    if not args:
        return """⚠️ **Comandos disponíveis:**

• `/secret adicionar <provedor> <chave> <valor>` - Salva um secret
• `/secret listar [provedor]` - Lista secrets (sem valores)
• `/secret remover <provedor> [chave]` - Remove secret
• `/secret verificar` - Verifica dependências faltantes

**Exemplos:**
• `/secret adicionar openweathermap api_key ABC123`
• `/secret listar`
• `/secret verificar`"""
    
    acao = args[0].lower()
    
    if acao == "adicionar" and len(args) >= 4:
        provedor = args[1]
        chave = args[2]
        valor = " ".join(args[3:])
        
        if vault.salvar_secret(provedor, chave, valor):
            return f"✅ **Secret salvo!**\n📦 Provedor: {provedor}\n🔑 Chave: {chave}\n📁 Local: data/secrets/{provedor}.json"
        else:
            return "❌ Erro ao salvar secret"
    
    elif acao == "listar":
        provedor = args[1] if len(args) > 1 else None
        resultado = vault.listar_secrets(provedor)
        
        if "erro" in resultado:
            return f"❌ {resultado['erro']}"
        
        if provedor:
            return f"📦 **{resultado['provedor']}**\n🔑 Chaves: {', '.join(resultado['chaves'])}\n🕐 Atualizado: {resultado['ultima_atualizacao']}"
        else:
            if resultado["total_provedores"] == 0:
                return "📦 Nenhum secret configurado"
            
            texto = f"📦 **{resultado['total_provedores']} provedores configurados:**\n\n"
            for prov, info in resultado["provedores"].items():
                texto += f"• **{prov}**: {', '.join(info['chaves'])}\n"
            return texto
    
    elif acao == "remover" and len(args) >= 2:
        provedor = args[1]
        chave = args[2] if len(args) > 2 else None
        
        if vault.remover_secret(provedor, chave):
            if chave:
                return f"🗑️ Chave '{chave}' removida de {provedor}"
            else:
                return f"🗑️ Provedor '{provedor}' removido completamente"
        else:
            return "❌ Secret não encontrado"
    
    elif acao == "verificar":
        resultado = vault.verificar_dependencias()
        
        if not resultado["faltando"]:
            return "✅ **Todas as dependências configuradas!**"
        
        texto = f"⚠️ **{len(resultado['faltando'])} dependências faltando:**\n\n"
        for dep in resultado["faltando"]:
            texto += f"• **{dep['provedor']}** ({dep['chave']}) - usado por {dep['plugin']}\n"
        texto += "\n💡 Use: `/secret adicionar <provedor> <chave> <valor>`"
        return texto
    
    else:
        return "⚠️ Comando inválido. Use `/secret` para ver ajuda"

if __name__ == "__main__":
    print(handler("/secret", []))
