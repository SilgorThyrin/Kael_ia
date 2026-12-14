from core.code_critic import validar_gdscript

class GodotPipeline:
    def __init__(self):
        pass

    def processar_e_salvar(self, codigo_gerado: str, caminho_destino: str) -> dict:
        # Code Critic em ação
        validacao = validar_gdscript(codigo_gerado)
        
        if not validacao["valido"]:
            return {
                "sucesso": False,
                "motivo": "O código gerado falhou na validação estática (Code Critic).",
                "erros": validacao["erros"],
                "codigo_original": codigo_gerado
            }
        
        # Se passou, salva o arquivo
        try:
            with open(caminho_destino, "w", encoding="utf-8") as f:
                f.write(codigo_gerado)
            return {
                "sucesso": True,
                "mensagem": f"Código validado e salvo em {caminho_destino}"
            }
        except Exception as e:
            return {"sucesso": False, "motivo": str(e)}

godot_pipeline = GodotPipeline()

# Alias de compatibilidade para o kael_executor (evita ImportError)
godot = GodotPipeline()

# Método de compatibilidade básico
def gerar_codigo_placeholder(*args, **kwargs):
    return "extends CharacterBody2D\n# Gerado via pipeline"
setattr(godot, 'gerar_codigo', gerar_codigo_placeholder)
