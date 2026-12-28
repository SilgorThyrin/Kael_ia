"""Integração Git Inteligente: commits descritivos, branches e PRs automáticos."""
import subprocess
import re
from typing import List, Dict, Optional


def _run_git(args: List[str], cwd: str = ".") -> str:
    """Executa comando git e retorna stdout."""
    try:
        result = subprocess.run(
            ["git"] + args,
            cwd=cwd,
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"Git failed: {e.stderr.strip()}")


def obter_diff_staged(cwd: str = ".") -> str:
    """Retorna o diff dos arquivos stageados."""
    return _run_git(["diff", "--cached"], cwd=cwd)


def obter_diff_unstaged(cwd: str = ".") -> str:
    """Retorna o diff dos arquivos não stageados."""
    return _run_git(["diff"], cwd=cwd)


def gerar_mensagem_commit(diff: str, llm=None) -> str:
    """
    Gera mensagem de commit no formato Conventional Commits baseada no diff.
    
    Returns:
        String com a mensagem de commit (ex: "feat(core): adiciona validação de entrada")
    """
    if llm is None:
        from core.fallback_manager import gerar_resposta_cloud
        llm = gerar_resposta_cloud
    
    # Truncar diff se for muito grande (max 2000 chars para o prompt)
    diff_resumido = diff[:2000] + ("\n... (diff truncado)" if len(diff) > 2000 else "")
    
    prompt = f"""Analise as mudanças no código abaixo e gere uma mensagem de commit no formato Conventional Commits.

Formato: <tipo>(<escopo>): <descrição curta>

Tipos válidos: feat, fix, docs, style, refactor, perf, test, chore

Mudanças:
```diff
{diff_resumido}
```

Regras:
- Use imperativo na descrição ("adiciona", não "adicionado")
- Máximo 72 caracteres na primeira linha
- Responda APENAS com a mensagem de commit, sem aspas ou texto extra.
"""
    
    try:
        msg = llm(prompt)
        # Limpar formatação
        msg = re.sub(r'^["\']|["\']$', '', msg.strip())
        msg = re.sub(r'^```.*\n|```$', '', msg.strip(), flags=re.MULTILINE)
        return msg.strip()
    except Exception as e:
        return f"chore: commit automático (falha ao gerar mensagem: {e})"


def commit_automatico(arquivos: List[str], mensagem: str = None, cwd: str = ".") -> Dict:
    """
    Adiciona arquivos e faz commit com mensagem gerada ou fornecida.
    
    Returns:
        {sucesso, mensagem, hash_commit}
    """
    try:
        # Stage arquivos
        if arquivos:
            _run_git(["add"] + arquivos, cwd=cwd)
        
        diff = obter_diff_staged(cwd=cwd)
        if not diff:
            return {"sucesso": False, "erro": "Nenhuma mudança para commitar"}
        
        # Gerar mensagem se não fornecida
        if not mensagem:
            from core.fallback_manager import gerar_resposta_cloud
            mensagem = gerar_mensagem_commit(diff, llm=gerar_resposta_cloud)
        
        # Commit
        _run_git(["commit", "-m", mensagem], cwd=cwd)
        
        # Obter hash do commit
        hash_commit = _run_git(["rev-parse", "HEAD"], cwd=cwd)
        
        return {"sucesso": True, "mensagem": mensagem, "hash_commit": hash_commit}
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}


def criar_branch_feature(nome: str, cwd: str = ".") -> Dict:
    """
    Cria e muda para uma branch de feature.
    
    Returns:
        {sucesso, branch_atual}
    """
    try:
        branch_name = f"feature/{nome.lower().replace(' ', '-')}"
        _run_git(["checkout", "-b", branch_name], cwd=cwd)
        return {"sucesso": True, "branch": branch_name}
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}


def gerar_descricao_pr(branch: str = None, cwd: str = ".") -> str:
    """
    Gera descrição de Pull Request baseada nos commits da branch atual.
    """
    try:
        # Obter commits desde que a branch divergiu da main/master
        base_branch = _run_git(["rev-parse", "--abbrev-ref", "origin/HEAD"], cwd=cwd).replace("origin/", "")
        if not base_branch:
            base_branch = "main"
        
        commits = _run_git(["log", f"{base_branch}..HEAD", "--oneline"], cwd=cwd)
        
        if not commits:
            return "Nenhum commit novo nesta branch."
        
        prompt = f"""Gere uma descrição de Pull Request em Markdown baseada nestes commits:

Commits:
{commits}

Seções obrigatórias:
1. **Resumo** (1 parágrafo)
2. **Mudanças** (lista com bullets)
3. **Testes** (como validar)

Responda APENAS com o Markdown, sem texto extra.
"""
        from core.fallback_manager import gerar_resposta_cloud
        return gerar_resposta_cloud(prompt)
    except Exception as e:
        return f"Erro ao gerar descrição de PR: {e}"
