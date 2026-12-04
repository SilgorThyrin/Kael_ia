"""Agente Revisor de Segurança: Analisa código procurando vulnerabilidades antes da aplicação."""
from __future__ import annotations
import re
import json

# Padrões de vulnerabilidades comuns
VULNERABILIDADES = {
    "shell_injection": {
        "padrao": r"subprocess\.[a-z]+\([^)]*shell\s*=\s*True",
        "severidade": "CRÍTICA",
        "descricao": "Uso de shell=True em subprocess permite injeção de comandos"
    },
    "eval_perigoso": {
        "padrao": r"\beval\s*\(",
        "severidade": "CRÍTICA",
        "descricao": "Uso de eval() pode executar código arbitrário"
    },
    "exec_perigoso": {
        "padrao": r"\bexec\s*\(",
        "severidade": "CRÍTICA",
        "descricao": "Uso de exec() pode executar código arbitrário"
    },
    "chave_exposta": {
        "padrao": r"(?:api_key|secret|password|token)\s*=\s*['\"][^'\"]{10,}['\"]",
        "severidade": "ALTA",
        "descricao": "Possível chave/segredo hardcoded no código"
    },
    "sql_injection": {
        "padrao": r"(?:execute|query)\s*\(\s*f['\"]|\.format\(",
        "severidade": "ALTA",
        "descricao": "Possível injeção SQL via string format"
    },
    "path_traversal": {
        "padrao": r"os\.path\.join\([^)]*\.\.",
        "severidade": "MÉDIA",
        "descricao": "Possível path traversal não validado"
    },
    "pickle_inseguro": {
        "padrao": r"pickle\.load\s*\(",
        "severidade": "ALTA",
        "descricao": "pickle.load pode executar código malicioso ao desserializar"
    },
    "request_sem_verify": {
        "padrao": r"requests\.[a-z]+\([^)]*verify\s*=\s*False",
        "severidade": "MÉDIA",
        "descricao": "Requisição HTTPS sem verificação de certificado"
    }
}

def revisar_codigo(caminho_arquivo: str) -> dict:
    """
    Analisa um arquivo Python procurando vulnerabilidades conhecidas.
    Retorna: {"arquivo": str, "vulnerabilidades": [{"linha": int, "tipo": str, "severidade": str, "descricao": str}], "score_seguranca": int}
    """
    try:
        with open(caminho_arquivo, 'r', encoding='utf-8') as f:
            linhas = f.readlines()
    except Exception as e:
        return {"arquivo": caminho_arquivo, "erro": str(e), "vulnerabilidades": [], "score_seguranca": 0}
    
    encontradas = []
    for num_linha, linha in enumerate(linhas, 1):
        # Pula comentários
        if linha.strip().startswith('#'):
            continue
        for tipo, info in VULNERABILIDADES.items():
            if re.search(info["padrao"], linha):
                encontradas.append({
                    "linha": num_linha,
                    "tipo": tipo,
                    "severidade": info["severidade"],
                    "descricao": info["descricao"],
                    "trecho": linha.strip()[:80]
                })
    
    # Calcula score de segurança (100 = perfeito, 0 = crítico)
    penalidade = sum(
        30 if v["severidade"] == "CRÍTICA" else 15 if v["severidade"] == "ALTA" else 5
        for v in encontradas
    )
    score = max(0, 100 - penalidade)
    
    return {
        "arquivo": caminho_arquivo,
        "vulnerabilidades": encontradas,
        "score_seguranca": score,
        "status": "APROVADO" if score >= 80 else "REVISAR" if score >= 50 else "BLOQUEADO"
    }

def revisar_todos_os_arquivos(diretorio: str = ".") -> dict:
    """Revisa todos os arquivos .py em um diretório."""
    from pathlib import Path
    resultados = []
    for arq in Path(diretorio).rglob("*.py"):
        if "sandbox_meta" in str(arq) or "__pycache__" in str(arq):
            continue
        resultados.append(revisar_codigo(str(arq)))
    
    score_medio = sum(r["score_seguranca"] for r in resultados) / len(resultados) if resultados else 0
    return {
        "total_arquivos": len(resultados),
        "score_medio": round(score_medio, 1),
        "status_geral": "APROVADO" if score_medio >= 80 else "REVISAR" if score_medio >= 50 else "BLOQUEADO",
        "resultados": resultados
    }

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Uso: python3 agents/security_reviewer.py <arquivo.py | --todos>")
        sys.exit(1)
    
    if sys.argv[1] == "--todos":
        resultado = revisar_todos_os_arquivos(".")
    else:
        resultado = revisar_codigo(sys.argv[1])
    
    print(json.dumps(resultado, indent=2, ensure_ascii=False))
