"""Fase 10 — Ferramentas GitHub e skills para o ToolCatalog (aditivo).

git_sync: add+commit+push via core/git_manager (credencial do Windows/gh).
github_api: buscar repos, ler arquivo remoto, listar releases (token: gh -> cofre).
instalar_skill: clona repo publico, exige SKILL.md, audita .py, instala em skills/.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import requests

BASE_DIR = Path(__file__).resolve().parent.parent


def _token_github():
    # 1) gh entrega sempre token fresco (renovado automaticamente)
    try:
        r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=10)
        t = (r.stdout or "").strip()
        if r.returncode == 0 and t:
            return t
    except Exception:
        pass
    # 2) fallback: cofre (PAT manual ou copia do gh)
    try:
        from core.secrets_vault import SecretsVault
        return SecretsVault().obter_secret("github", "token") or None
    except Exception:
        return None


def _headers_github(raw=False):
    h = {"Accept": "application/vnd.github.raw+json" if raw else "application/vnd.github+json",
         "User-Agent": "Kael-Agent/1.0"}
    t = _token_github()
    if t:
        h["Authorization"] = f"Bearer {t}"
    return h


def _git_sync(repo, mensagem=None, arquivos=None, push=True):
    from core.git_manager import commit_automatico, _run_git
    if not (Path(repo) / ".git").is_dir():
        return {"sucesso": False, "erro": f"nao e um repositorio git: {repo}"}
    res = commit_automatico(arquivos or ["-A"], mensagem, cwd=repo)
    if not res.get("sucesso"):
        return res
    out = {"sucesso": True, "mensagem": res.get("mensagem"), "hash_commit": res.get("hash_commit")}
    if push:
        try:
            out["push"] = _run_git(["push", "origin", "HEAD"], cwd=repo)[:500]
        except Exception as e:
            out["sucesso"] = False
            out["erro"] = f"commit ok, push falhou: {e}"
    return out


def _github_api(acao, query=None, repo=None, caminho=None, ref="main", limite=5):
    acao = str(acao or "").strip().lower()
    if acao == "buscar_repos":
        from scripts.github_busca import buscar_repos_github
        return {"sucesso": True, "resultado": buscar_repos_github(str(query or ""), int(limite or 5))}
    if not repo or not re.fullmatch(r"[\w.-]+/[\w.-]+", str(repo)):
        return {"sucesso": False, "erro": "repo invalido; use 'owner/nome'"}
    if acao == "ler_arquivo":
        if not caminho:
            return {"sucesso": False, "erro": "informe 'caminho'"}
        url = f"https://api.github.com/repos/{repo}/contents/{str(caminho).lstrip('/')}"
        r = requests.get(url, headers=_headers_github(raw=True), params={"ref": ref}, timeout=20)
        if r.status_code != 200:
            return {"sucesso": False, "erro": f"HTTP {r.status_code}: {r.text[:200]}"}
        return {"sucesso": True, "repo": repo, "caminho": caminho, "ref": ref,
                "conteudo": r.text[:8000], "truncado": len(r.text) > 8000}
    if acao == "listar_releases":
        r = requests.get(f"https://api.github.com/repos/{repo}/releases",
                         headers=_headers_github(), params={"per_page": min(int(limite or 5), 10)}, timeout=20)
        if r.status_code != 200:
            return {"sucesso": False, "erro": f"HTTP {r.status_code}: {r.text[:200]}"}
        rel = [{"tag": x.get("tag_name"), "nome": x.get("name"), "data": x.get("published_at")} for x in r.json()]
        return {"sucesso": True, "repo": repo, "releases": rel}
    return {"sucesso": False, "erro": "acao invalida: buscar_repos | ler_arquivo | listar_releases"}


def _instalar_skill_dir(origem, nome, skills_dir=None, registrar=True):
    origem = Path(origem)
    skill_md = origem / "SKILL.md"
    if not skill_md.is_file():
        return {"sucesso": False, "erro": "SKILL.md nao encontrado — nao e uma skill valida"}
    from core.security_auditor import auditar_arquivo_python
    graves = []
    py_files = [p for p in origem.rglob("*.py") if "__pycache__" not in str(p)]
    for p in py_files:
        for v in auditar_arquivo_python(str(p)):
            if str(v.get("severidade", "")).lower() in ("critico", "crítico", "alto"):
                graves.append(f"{p.name}:{v.get('linha')} {v.get('tipo')}")
    if graves:
        return {"sucesso": False, "erro": "skill bloqueada pelo auditor: " + "; ".join(graves[:5])}
    nome = re.sub(r"[^a-zA-Z0-9_-]+", "-", str(nome)).strip("-").lower() or "skill"
    destino = (skills_dir or BASE_DIR / "skills") / nome
    if destino.exists():
        return {"sucesso": False, "erro": f"skill '{nome}' ja existe em {destino}"}
    shutil.copytree(origem, destino, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    registrado = False
    if registrar:
        try:
            from core.skill_manager import get_skill_manager
            keywords = [nome]
            man = origem / "manifest.json"
            if man.is_file():
                try:
                    keywords = list(json.loads(man.read_text(encoding="utf-8")).get("keywords") or [nome])
                except Exception:
                    pass
            instrucoes = skill_md.read_text(encoding="utf-8", errors="replace")[:8000]
            get_skill_manager().adicionar(nome, ", ".join(str(k) for k in keywords), instrucoes)
            registrado = True
        except Exception:
            pass
    return {"sucesso": True, "nome": nome, "caminho": str(destino),
            "arquivos_py": len(py_files), "registrada_no_chat": registrado}


def _instalar_skill(repo, subpasta=None, nome=None):
    repo = str(repo or "").strip().removesuffix(".git")
    m = re.fullmatch(r"(?:https://github\.com/)?([\w.-]+/[\w.-]+)", repo)
    if not m:
        return {"sucesso": False, "erro": "repo invalido; use 'owner/nome' ou URL do GitHub"}
    slug = m.group(1)
    data_dir = BASE_DIR / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=str(data_dir)) as tmp:
        try:
            proc = subprocess.run(["git", "clone", "--depth", "1", f"https://github.com/{slug}.git", tmp],
                                  capture_output=True, text=True, timeout=120)
        except subprocess.TimeoutExpired:
            return {"sucesso": False, "erro": "clone expirou (120s)"}
        if proc.returncode != 0:
            return {"sucesso": False, "erro": f"clone falhou: {(proc.stderr or '')[:300]}"}
        origem = (Path(tmp) / subpasta).resolve() if subpasta else Path(tmp).resolve()
        if not str(origem).startswith(str(Path(tmp).resolve())):
            return {"sucesso": False, "erro": "subpasta invalida"}
        return _instalar_skill_dir(origem, nome=nome or slug.split("/")[-1])


def specs_extras(catalog):
    """Registra as 3 ferramentas no ToolCatalog (chamado no __post_init__)."""
    from agent.tools import ToolSpec

    def git_sync(caminho_repo: str, mensagem=None, arquivos=None, push=True):
        return _git_sync(catalog._resolver_caminho(caminho_repo), mensagem, arquivos, push)

    def github_api(acao: str, query=None, repo=None, caminho=None, ref="main", limite=5):
        return _github_api(acao, query=query, repo=repo, caminho=caminho, ref=ref, limite=limite)

    def instalar_skill(repo: str, subpasta=None, nome=None):
        return _instalar_skill(repo, subpasta=subpasta, nome=nome)

    return [
        ToolSpec("git_sync", "Faz add+commit+push num repositorio local (mensagem opcional gerada via LLM).",
                 {"type": "object", "properties": {
                     "caminho_repo": {"type": "string"},
                     "mensagem": {"type": "string"},
                     "arquivos": {"type": "array", "items": {"type": "string"}},
                     "push": {"type": "boolean", "description": "Padrao true"}},
                  "required": ["caminho_repo"]}, "execute", git_sync),
        ToolSpec("github_api", "GitHub sem clonar: buscar_repos(query), ler_arquivo(repo,caminho,ref), listar_releases(repo).",
                 {"type": "object", "properties": {
                     "acao": {"type": "string", "enum": ["buscar_repos", "ler_arquivo", "listar_releases"]},
                     "query": {"type": "string"}, "repo": {"type": "string", "description": "owner/nome"},
                     "caminho": {"type": "string"}, "ref": {"type": "string"}, "limite": {"type": "integer"}},
                  "required": ["acao"]}, "network", github_api),
        ToolSpec("instalar_skill", "Instala skill de repo GitHub publico: exige SKILL.md, audita .py, copia p/ skills/ e registra no chat.",
                 {"type": "object", "properties": {
                     "repo": {"type": "string", "description": "owner/nome ou URL"},
                     "subpasta": {"type": "string"}, "nome": {"type": "string"}},
                  "required": ["repo"]}, "write", instalar_skill),
    ]
