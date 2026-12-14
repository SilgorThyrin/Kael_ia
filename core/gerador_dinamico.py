"""Gerador dinâmico v6: cloud-first + validação + loop de feedback real."""
import re
import difflib
from core.fallback_manager import gerar_resposta_cloud
from core.validador_codigo import validar
from core.executor_sandbox import executar_codigo

REGRAS = {
    "gdscript": {
        "sintaxe": "Godot 4 GDScript: extends, var, func, signal",
        "semantica": "Personagem 2D precisa de move_and_slide(), CharacterBody2D",
        "exemplo": """extends CharacterBody2D
var gravity = 980.0
func _physics_process(delta):
    velocity.y += gravity * delta
    move_and_slide()"""
    },
    "lua": {
        "sintaxe": "Roblox: local, function, end, Part.Touched:Connect",
        "semantica": "Eventos usam :Connect(callback), não hit.Part",
        "exemplo": """local part = Instance.new("Part")
part.Parent = workspace
part.Touched:Connect(function(hit)
    print("Tocou: " .. hit.Name)
end)"""
    },
    "python": {
        "sintaxe": "Python 3: def, if __name__, argparse",
        "semantica": "CLI precisa de main() e argparse.ArgumentParser",
        "exemplo": """import argparse
def main():
    parser = argparse.ArgumentParser()
    args = parser.parse_args()
    print("Hello")
if __name__ == "__main__":
    main()"""
    }
}

def _extrair_codigo(texto: str) -> str:
    """Remove markdown code blocks."""
    texto = re.sub(r'^```\w*\n?', '', texto.strip())
    texto = re.sub(r'\n?```$', '', texto.strip())
    return texto

def gerar_codigo_llm(objetivo: str, linguagem: str = "python", max_tentativas: int = 3) -> dict:
    """
    Gera código via LLM cloud-first com validação e loop de feedback real.
    
    Args:
        objetivo: Descrição do que o código deve fazer
        linguagem: python, gdscript, ou lua
        max_tentativas: Máximo de tentativas com feedback
    
    Returns:
        {"sucesso": bool, "codigo": str, "linguagem": str, "origem": str, "tentativas": int, "historico": list}
    """
    regras = REGRAS.get(linguagem, REGRAS["python"])
    
    prompt = f"""Gere código {linguagem} para: {objetivo}

Regras de sintaxe: {regras['sintaxe']}
Regras semânticas: {regras['semantica']}

Exemplo válido:
{regras['exemplo']}

Responda APENAS com o código, sem explicações."""

    historico = []
    
    for tentativa in range(max_tentativas):
        try:
            # Gera código via cloud
            codigo_bruto = gerar_resposta_cloud(prompt)
            codigo = _extrair_codigo(codigo_bruto)
            
            # Validação estática
            validacao = validar(codigo, linguagem)
            if not validacao["sucesso"]:
                erro_msg = f"Validação estática falhou: {validacao['erro']}"
                historico.append({"tentativa": tentativa + 1, "erro": erro_msg, "codigo": codigo[:200]})
                prompt += f"\n\nErro na tentativa {tentativa + 1}: {erro_msg}. Corrija."
                continue
            
            # Loop de feedback real (só para Python)
            if linguagem == "python":
                execucao = executar_codigo(codigo, timeout=10)
                if not execucao["sucesso"]:
                    erro_msg = f"Erro de runtime: {execucao['erro']}"
                    historico.append({"tentativa": tentativa + 1, "erro": erro_msg, "codigo": codigo[:200]})
                    prompt += f"\n\nErro na tentativa {tentativa + 1}: {erro_msg}. Corrija."
                    continue
                
                # Sucesso total
                return {
                    "sucesso": True,
                    "codigo": codigo,
                    "linguagem": linguagem,
                    "origem": "cloud",
                    "tentativas": tentativa + 1,
                    "historico": historico,
                    "output": execucao["output"]
                }
            else:
                # GDScript/Lua: só validação estática
                return {
                    "sucesso": True,
                    "codigo": codigo,
                    "linguagem": linguagem,
                    "origem": "cloud",
                    "tentativas": tentativa + 1,
                    "historico": historico
                }
        
        except Exception as e:
            if tentativa == max_tentativas - 1:
                return {"sucesso": False, "erro": str(e), "historico": historico}
    
    return {"sucesso": False, "erro": "Falhou após múltiplas tentativas", "historico": historico}
