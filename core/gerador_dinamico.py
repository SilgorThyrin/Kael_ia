"""Gerador dinâmico v7: cloud-first + validação + execução real + avaliação de qualidade."""
import re
from core.fallback_manager import gerar_resposta_cloud
from core.validador_codigo import validar
from core.executor_sandbox import executar_codigo
from core.quality_evaluator import avaliar_qualidade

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
    regras = REGRAS.get(linguagem, REGRAS["python"])

    # Cache de aprendizado (#12): reutiliza solucao nota>=8 se muito similar
    try:
        from core.memorias_aprendizado import get_memoria_aprendizado
        hits = get_memoria_aprendizado().buscar(objetivo, top_k=1, threshold_similaridade=0.85)
        if hits and hits[0].get("linguagem") == linguagem:
            get_memoria_aprendizado().incrementar_uso(hits[0]["codigo_hash"])
            return {"sucesso": True, "codigo": hits[0]["codigo"], "linguagem": linguagem,
                    "origem": "cache_aprendizado", "tentativas": 0, "historico": [],
                    "avaliacao_qualidade": {"nota": hits[0]["nota"],
                                            "justificativa": "reutilizado do cache de aprendizado",
                                            "sugestao_melhoria": "nenhuma"}}
    except Exception:
        pass
    
    prompt = f"""Gere código {linguagem} para: {objetivo}

Regras de sintaxe: {regras['sintaxe']}
Regras semânticas: {regras['semantica']}

Exemplo válido:
{regras['exemplo']}

Responda APENAS com o código, sem explicações."""

    historico = []
    
    for tentativa in range(max_tentativas):
        try:
            codigo_bruto = gerar_resposta_cloud(prompt)
            codigo = _extrair_codigo(codigo_bruto)
            
            # 1. Validação estática
            validacao = validar(codigo, linguagem)
            if not validacao["sucesso"]:
                erro_msg = f"Validação estática falhou: {validacao['erro']}"
                historico.append({"tentativa": tentativa + 1, "tipo": "sintaxe", "erro": erro_msg})
                prompt += f"\n\nErro de sintaxe na tentativa {tentativa + 1}: {erro_msg}. Corrija."
                continue
            
            # 2. Loop de feedback real (só para Python)
            execucao = {"sucesso": True, "output": ""}
            if linguagem == "python":
                execucao = executar_codigo(codigo, timeout=10)
                if not execucao["sucesso"]:
                    erro_msg = f"Erro de runtime: {execucao['erro']}"
                    historico.append({"tentativa": tentativa + 1, "tipo": "runtime", "erro": erro_msg})
                    prompt += f"\n\nErro de execução na tentativa {tentativa + 1}: {erro_msg}. Corrija."
                    continue
            
            # 3. Avaliação de Qualidade (se passou na execução)
            if linguagem == "python" and execucao["sucesso"]:
                avaliacao = avaliar_qualidade(objetivo, codigo, execucao["output"], linguagem)
                
                if avaliacao["nota"] < 8:
                    erro_msg = f"Qualidade baixa (Nota {avaliacao['nota']}/10). Justificativa: {avaliacao['justificativa']}. Sugestão: {avaliacao['sugestao_melhoria']}"
                    historico.append({"tentativa": tentativa + 1, "tipo": "qualidade", "erro": erro_msg})
                    prompt += f"\n\nAvaliação de Qualidade na tentativa {tentativa + 1}: {erro_msg}. Melhore o código para atingir nota 10."
                    continue
                
                # Sucesso total com alta qualidade
                # Hook #13: gerar testes automaticamente para Python
                testes_result = {}
                if linguagem == "python" and avaliacao["nota"] >= 8:
                    try:
                        from core.gerador_testes import gerar_e_validar
                        testes_result = gerar_e_validar(codigo)
                    except Exception:
                        pass
                try:
                    from core.memorias_aprendizado import get_memoria_aprendizado
                    get_memoria_aprendizado().salvar(objetivo, codigo, avaliacao["nota"], linguagem)
                except Exception:
                    pass
                return {
                    "sucesso": True,
                    "codigo": codigo,
                    "linguagem": linguagem,
                    "origem": "cloud",
                    "tentativas": tentativa + 1,
                    "historico": historico,
                    "output": execucao["output"],
                    "avaliacao_qualidade": avaliacao
                }
            else:
                # GDScript/Lua: só validação estática (sem avaliação de qualidade por enquanto)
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
