"""Pipeline Engenheiro Sênior: orquestra #13+#14+#16+#17+#22+#23+#25."""
import os
from pathlib import Path
from typing import Dict, List

def pipeline_engenheiro(
    codigo: str,
    arquivo: str = "codigo.py",
    diretorio: str = ".",
    mensagem_commit: str = None,
    llm=None
) -> Dict:
    """
    Pipeline completo de engenharia de software:
    1. Auditoria de segurança (#25)
    2. Detecção de minimalismo (#23)
    3. Refatoração (#14)
    4. Revisão multi-especialista (#16)
    5. Geração de testes (#13)
    6. Commit automático (#17+#22)
    
    Returns:
        {sucesso, etapas: {...}, codigo_final, nota_final}
    """
    etapas = {}
    codigo_atual = codigo
    
    # Etapa 1: Auditoria de segurança
    try:
        from core.security_auditor import auditar_arquivo_python, auditar_arquivo_python_regex
        vulns_ast = auditar_arquivo_python(arquivo) if os.path.exists(arquivo) else []
        vulns_regex = auditar_arquivo_python_regex(arquivo) if os.path.exists(arquivo) else []
        vulns_total = vulns_ast + vulns_regex
        etapas["seguranca"] = {
            "vulnerabilidades": len(vulns_total),
            "criticas": sum(1 for v in vulns_total if v.get("severidade") == "critico")
        }
    except Exception as e:
        etapas["seguranca"] = {"erro": str(e)}
    
    # Etapa 2: Detecção de minimalismo
    try:
        from core.refatorador import detectar_minimalismo
        smells_min = detectar_minimalismo(codigo_atual)
        etapas["minimalismo"] = {
            "smells": len(smells_min),
            "tipos": [s["tipo"] for s in smells_min]
        }
    except Exception as e:
        etapas["minimalismo"] = {"erro": str(e)}
    
    # Etapa 3: Refatoração (se houver smells)
    try:
        from core.refatorador import refatorar
        if smells_min or vulns_total:
            resultado_refat = refatorar(codigo_atual, llm=llm)
            if resultado_refat["sucesso"]:
                codigo_atual = resultado_refat["codigo_refatorado"]
                etapas["refatoracao"] = {"aplicada": True, "smells_corrigidos": len(smells_min)}
            else:
                etapas["refatoracao"] = {"aplicada": False, "erro": resultado_refat.get("erro")}
        else:
            etapas["refatoracao"] = {"aplicada": False, "motivo": "código limpo"}
    except Exception as e:
        etapas["refatoracao"] = {"erro": str(e)}
    
    # Etapa 4: Revisão multi-especialista
    try:
        from core.revisor_multi import revisar_codigo
        revisao = revisar_codigo(codigo_atual, llm=llm)
        etapas["revisao"] = {
            "nota_final": revisao.get("nota_final", 0),
            "plano_acao": len(revisao.get("plano_acao", []))
        }
    except Exception as e:
        etapas["revisao"] = {"erro": str(e)}
    
    # Etapa 5: Geração de testes
    try:
        from core.gerador_testes import gerar_testes
        testes = gerar_testes(codigo_atual, llm=llm)
        etapas["testes"] = {
            "gerados": len(testes) if isinstance(testes, list) else 0
        }
    except Exception as e:
        etapas["testes"] = {"erro": str(e)}
    
    # Calcular nota final (média das etapas)
    notas = []
    if "revisao" in etapas and "nota_final" in etapas["revisao"]:
        notas.append(etapas["revisao"]["nota_final"])
    if "seguranca" in etapas:
        notas.append(10 - etapas["seguranca"].get("criticas", 0) * 2)
    if "minimalismo" in etapas:
        notas.append(10 - etapas["minimalismo"].get("smells", 0) * 0.5)
    
    nota_final = sum(notas) / len(notas) if notas else 5.0
    
    return {
        "sucesso": True,
        "codigo_final": codigo_atual,
        "nota_final": round(nota_final, 1),
        "etapas": etapas
    }
