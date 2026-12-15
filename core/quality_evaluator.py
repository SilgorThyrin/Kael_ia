"""Avaliador de qualidade de código gerado pelo Kael."""
import json
import re
from core.fallback_manager import gerar_resposta_cloud

CRITERIOS = """
1. Correção: O código atende ao objetivo sem erros de lógica?
2. Eficiência: Usa as melhores práticas e estruturas otimizadas?
3. Legibilidade: Nomes de variáveis claros, formatação limpa (PEP 8)?
4. Robustez: Trata casos de borda e erros potenciais?
"""

def avaliar_qualidade(objetivo: str, codigo: str, output_execucao: str = "", linguagem: str = "python") -> dict:
    """
    Avalia a qualidade do código gerado e retorna uma nota de 0 a 10.
    """
    prompt = f"""Você é um revisor de código sênior e rigoroso. Avalie o seguinte código gerado para o objetivo: "{objetivo}".

Linguagem: {linguagem}
Código:
```{linguagem}
{codigo}
```

Output da execução (se houver):
{output_execucao or "Nenhum output de execução disponível."}

Critérios de avaliação:
{CRITERIOS}

Retorne APENAS um JSON válido no seguinte formato, sem markdown ou texto extra:
{{
  "nota": <inteiro de 0 a 10>,
  "justificativa": "<breve explicação de 1-2 frases destacando pontos fortes e fracos>",
  "sugestao_melhoria": "<o que exatamente deve ser mudado para chegar na nota 10, ou 'nenhuma' se já estiver perfeito>"
}}
"""
    try:
        resposta = gerar_resposta_cloud(prompt)
        # Limpar markdown se o LLM insistir em colocar
        resposta = re.sub(r'^```json\s*', '', resposta.strip())
        resposta = re.sub(r'\s*```$', '', resposta.strip())
        
        dados = json.loads(resposta)
        
        # Validação básica do JSON
        if "nota" not in dados or "justificativa" not in dados:
            raise ValueError("JSON inválido retornado pelo avaliador")
            
        return {
            "sucesso": True,
            "nota": int(dados["nota"]),
            "justificativa": dados["justificativa"],
            "sugestao_melhoria": dados.get("sugestao_melhoria", "Nenhuma")
        }
    except Exception as e:
        # Fallback seguro: se o avaliador falhar, assumimos nota 7 para não travar o loop
        return {
            "sucesso": False,
            "erro": str(e),
            "nota": 7,
            "justificativa": "Falha na avaliação automática, assumindo nota padrão.",
            "sugestao_melhoria": "Revisar manualmente."
        }
