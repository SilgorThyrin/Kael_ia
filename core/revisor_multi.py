"""Revisão Multi-Especialista: 3 revisores focados consolidam feedback."""
import re
from typing import List, Dict


ESPECIALISTAS = {
    "seguranca": {
        "foco": "vulnerabilidades, injeção, validação de entrada, sanitização",
        "prompt": "Analise o código abaixo APENAS do ponto de vista de SEGURANÇA:\n- Vulnerabilidades (injeção SQL, XSS, path traversal)\n- Validação de entrada\n- Sanitização de dados\n- Permissões e autenticação\n\nCódigo:\n```python\n{codigo}\n```\n\nRetorne APENAS JSON: {{\"nota\": 0-10, \"problemas\": [\"lista de problemas\"], \"sugestoes\": [\"como corrigir\"]}}"
    },
    "performance": {
        "foco": "complexidade, loops aninhados, alocação, cache",
        "prompt": "Analise o código abaixo APENAS do ponto de vista de PERFORMANCE:\n- Complexidade de tempo/espaço\n- Loops aninhados desnecessários\n- Alocação de memória\n- Oportunidades de cache/memoização\n\nCódigo:\n```python\n{codigo}\n```\n\nRetorne APENAS JSON: {{\"nota\": 0-10, \"problemas\": [\"lista de problemas\"], \"sugestoes\": [\"como otimizar\"]}}"
    },
    "legibilidade": {
        "foco": "nomes claros, PEP 8, comentários, estrutura",
        "prompt": "Analise o código abaixo APENAS do ponto de vista de LEGIBILIDADE:\n- Nomes de variáveis/funções claros\n- Formatação PEP 8\n- Comentários e docstrings\n- Estrutura e organização\n\nCódigo:\n```python\n{codigo}\n```\n\nRetorne APENAS JSON: {{\"nota\": 0-10, \"problemas\": [\"lista de problemas\"], \"sugestoes\": [\"como melhorar\"]}}"
    }
}


def _extrair_json(texto: str) -> Dict:
    """Extrai JSON de resposta LLM (tolerante a markdown)."""
    texto = re.sub(r'^```json\s*', '', texto.strip())
    texto = re.sub(r'\s*```$', '', texto.strip())
    try:
        import json
        return json.loads(texto)
    except Exception:
        return {"nota": 5, "problemas": ["Falha ao parsear resposta"], "sugestoes": []}


def revisar_codigo(codigo: str, llm=None) -> Dict:
    """
    Revisa código com 3 especialistas e consolida feedback.
    
    Returns:
        {sucesso, nota_final, revisoes: {seguranca, performance, legibilidade}, plano_acao}
    """
    if llm is None:
        from core.fallback_manager import gerar_resposta_cloud
        llm = gerar_resposta_cloud
    
    revisoes = {}
    
    for especialidade, config in ESPECIALISTAS.items():
        prompt = config["prompt"].format(codigo=codigo)
        try:
            resposta = llm(prompt)
            revisoes[especialidade] = _extrair_json(resposta)
        except Exception as e:
            revisoes[especialidade] = {"nota": 5, "problemas": [str(e)], "sugestoes": []}
    
    # Calcular nota final (média ponderada: segurança 40%, performance 30%, legibilidade 30%)
    notas = [r.get("nota", 5) for r in revisoes.values()]
    pesos = [0.4, 0.3, 0.3]
    nota_final = sum(n * p for n, p in zip(notas, pesos))
    
    # Consolidar plano de ação (priorizar problemas de segurança)
    plano_acao = []
    for especialidade in ["seguranca", "performance", "legibilidade"]:
        rev = revisoes[especialidade]
        for problema in rev.get("problemas", []):
            sugestoes = rev.get("sugestoes", [])
            plano_acao.append({
                "especialidade": especialidade,
                "problema": problema,
                "sugestao": sugestoes[0] if sugestoes else None,
                "prioridade": "alta" if especialidade == "seguranca" else "media"
            })
    
    return {
        "sucesso": True,
        "nota_final": round(nota_final, 1),
        "revisoes": revisoes,
        "plano_acao": plano_acao
    }


def revisar_com_refatoracao(codigo: str, llm=None) -> Dict:
    """
    Revisa e refatora automaticamente se nota < 8.
    
    Returns:
        {sucesso, nota_original, nota_refatorada, codigo_refatorado, revisoes}
    """
    revisao = revisar_codigo(codigo, llm=llm)
    
    if revisao["nota_final"] >= 8:
        return {
            "sucesso": True,
            "nota_original": revisao["nota_final"],
            "nota_refatorada": revisao["nota_final"],
            "codigo_refatorado": codigo,
            "revisoes": revisao["revisoes"],
            "plano_acao": revisao["plano_acao"]
        }
    
    # Refatorar baseado no plano de ação
    try:
        from core.refatorador import refatorar
        resultado = refatorar(codigo, llm=llm)
        if resultado["sucesso"]:
            # Re-revisar código refatorado
            nova_revisao = revisar_codigo(resultado["codigo_refatorado"], llm=llm)
            return {
                "sucesso": True,
                "nota_original": revisao["nota_final"],
                "nota_refatorada": nova_revisao["nota_final"],
                "codigo_refatorado": resultado["codigo_refatorado"],
                "revisoes": nova_revisao["revisoes"],
                "plano_acao": nova_revisao["plano_acao"]
            }
    except Exception:
        pass
    
    return {
        "sucesso": False,
        "nota_original": revisao["nota_final"],
        "nota_refatorada": revisao["nota_final"],
        "codigo_refatorado": codigo,
        "revisoes": revisao["revisoes"],
        "plano_acao": revisao["plano_acao"]
    }
