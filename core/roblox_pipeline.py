from core.code_critic import validar_luau

class RobloxPipeline:
    def __init__(self):
        pass

    def processar_e_salvar(self, codigo_gerado: str, caminho_destino: str) -> dict:
        # Code Critic em ação
        validacao = validar_luau(codigo_gerado)
        
        if not validacao["valido"]:
            return {
                "sucesso": False,
                "motivo": "O código Luau gerado falhou na validação estática.",
                "erros": validacao["erros"],
                "codigo_original": codigo_gerado
            }
        
        # Se passou, salva o arquivo
        try:
            with open(caminho_destino, "w", encoding="utf-8") as f:
                f.write(codigo_gerado)
            return {
                "sucesso": True,
                "mensagem": f"Código Luau validado e salvo em {caminho_destino}"
            }
        except Exception as e:
            return {"sucesso": False, "motivo": str(e)}

roblox_pipeline = RobloxPipeline()

# Alias de compatibilidade para o kael_executor (evita ImportError)
roblox = RobloxPipeline()

# Método de compatibilidade básico
def gerar_codigo_placeholder(*args, **kwargs):
    return "local Players = game:GetService('Players')\n-- Gerado via pipeline"
setattr(roblox, 'gerar_codigo', gerar_codigo_placeholder)
