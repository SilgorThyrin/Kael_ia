"""Agente de CI/CD e Release: automação de pré-commit, changelog e tagging."""
import subprocess
import re
from pathlib import Path
from typing import List, Dict, Optional

def obter_status_git(cwd: str = ".") -> Dict:
    """Obtém o status atual do repositório git."""
    try:
        status = subprocess.run(["git", "status", "--porcelain"], cwd=cwd, capture_output=True, text=True, check=True)
        arquivos = [line.strip() for line in status.stdout.strip().split('\n') if line.strip()]
        
        ultimo_commit = subprocess.run(["git", "log", "-1", "--oneline"], cwd=cwd, capture_output=True, text=True, check=True)
        
        ultima_tag = subprocess.run(["git", "describe", "--tags", "--abbrev=0"], cwd=cwd, capture_output=True, text=True)
        tag = ultima_tag.stdout.strip() if ultima_tag.returncode == 0 else "nenhuma"
        
        return {
            "sucesso": True,
            "arquivos_modificados": arquivos,
            "ultimo_commit": ultimo_commit.stdout.strip(),
            "ultima_tag": tag
        }
    except subprocess.CalledProcessError as e:
        return {"sucesso": False, "erro": f"Erro ao ler status git: {e.stderr}"}
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}


def gerar_changelog(commits: List[str], llm=None) -> str:
    """Gera um CHANGELOG.md formatado a partir de uma lista de commits."""
    if not commits:
        return "Nenhum novo commit para documentar."
    
    if llm is None:
        from core.fallback_manager import gerar_resposta_cloud
        llm = gerar_resposta_cloud
    
    lista_commits = "\n".join(f"- {c}" for c in commits)
    
    prompt = f"""Gere um CHANGELOG.md em Markdown baseado nestes commits.

Commits:
{lista_commits}

Formato esperado:
## [Versão Sugerida] - YYYY-MM-DD
### Adicionado
- ...
### Corrigido
- ...
### Alterado
- ...

Responda APENAS com o conteúdo do Markdown, sem texto extra.
"""
    try:
        return llm(prompt).strip()
    except Exception as e:
        return f"Erro ao gerar changelog: {e}\n\nCommits brutos:\n{lista_commits}"


def executar_pre_commit_checks(cwd: str = ".") -> Dict:
    """Executa verificações de pré-commit (ex: testes unitários)."""
    try:
        result = subprocess.run(
            ["python3", "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=60
        )
        
        passed = "OK" in result.stdout and "FAILED" not in result.stdout
        match = re.search(r"Ran \d+ tests? in [\d.]+s\s+(OK|FAILED.*)", result.stdout)
        resumo = match.group(0) if match else "Resumo não encontrado"
        
        return {
            "sucesso": passed,
            "resumo": resumo,
            "output_completo": result.stdout[-500:] + result.stderr[-500:]
        }
    except subprocess.TimeoutExpired:
        return {"sucesso": False, "resumo": "Timeout ao executar testes", "output_completo": ""}
    except Exception as e:
        return {"sucesso": False, "resumo": str(e), "output_completo": ""}


def criar_release(version: str, mensagem: str = None, cwd: str = ".") -> Dict:
    """Cria uma tag de release e prepara o changelog."""
    try:
        status = obter_status_git(cwd)
        if status["sucesso"] and status["arquivos_modificados"]:
            return {"sucesso": False, "erro": "Existem arquivos modificados não commitados. Faça commit antes de criar uma release."}
        
        ultima_tag = status.get("ultima_tag", "nenhuma")
        if ultima_tag == "nenhuma":
            commits_raw = subprocess.run(["git", "log", "--oneline"], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip().split('\n')
        else:
            commits_raw = subprocess.run(["git", "log", f"{ultima_tag}..HEAD", "--oneline"], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip().split('\n')
        
        commits = [c for c in commits_raw if c]
        changelog_content = gerar_changelog(commits)
        
        subprocess.run(["git", "tag", "-a", version, "-m", mensagem or f"Release {version}"], cwd=cwd, check=True)
        
        return {
            "sucesso": True,
            "version": version,
            "commits_inclusos": len(commits),
            "changelog_gerado": changelog_content,
            "mensagem": f"Tag {version} criada com sucesso com {len(commits)} commits."
        }
    except subprocess.CalledProcessError as e:
        return {"sucesso": False, "erro": f"Erro no git: {e.stderr}"}
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}
