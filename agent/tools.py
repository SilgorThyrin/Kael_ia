"""Catálogo único de ferramentas do agente Kael.

Toda ação passa por: tool_guard (padrões bloqueados) + resolução de caminho
dentro das raízes permitidas + execução sem shell (lista de argumentos). É o único caminho
de execução do loop do agente (agent/loop.py), do react_loop e do
skills/kael_executor legado.
"""
import json
import os
import shlex
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

BASE_DIR = Path(__file__).resolve().parent.parent

try:
    from core.tool_guard import validar_subtask, CAMINHOS_PROIBIDOS
except Exception:
    CAMINHOS_PROIBIDOS = ("/system/", "/proc/", "/sys/", "/dev/", "/data/data/")

def validar_subtask(subtask, project_path=""):
    return {"ok": bool(subtask), "erro": "" if subtask else "vazio"}

COMANDOS_PERMITIDOS = {
    "python", "python3", "pip", "pip3", "git", "ls", "dir",
    "cat", "type", "echo", "pwd", "which", "where", "gh",
}
_METACARACTERES_SHELL = (";", "&&", "||", "|", ">", "<", "`", "$(")

def _raizes_padrao() -> list:
    env = os.getenv("KAEL_AGENT_ROOTS", "").strip()
    if env:
        brutas = [p for p in env.split(os.pathsep) if p.strip()]
    else:
        brutas = [str(BASE_DIR), "~/Kael_ia", "~/Projetos", "~/storage/shared"]
    raizes = []
    for p in brutas:
        rp = os.path.realpath(os.path.expanduser(p))
        if rp not in raizes:
            raizes.append(rp)
    return raizes

@dataclass
class ToolSpec:
    name: str
    description: str
    parameters: dict
    capability: str
    handler: Callable

@dataclass
class ToolCatalog:
    roots: list = field(default_factory=_raizes_padrao)

    def __post_init__(self):
        self.roots = [os.path.realpath(os.path.expanduser(str(r))) for r in self.roots]
        self._specs = {}
        for spec in self._build_specs():
            self._specs[spec.name] = spec
        # Fase 10: ferramentas GitHub/skills (aditivo, opcional)
        try:
            from agent.tools_github import specs_extras
            for spec in specs_extras(self):
                self._specs[spec.name] = spec
        except Exception:
            pass

    def _resolver_caminho(self, caminho: str) -> str:
        if not caminho or not str(caminho).strip():
            raise ValueError("caminho vazio")
        bruto = str(caminho)
        if ".." in bruto.split("/") or ".." in bruto.split("\\"):
            raise ValueError("path traversal detectado: use caminhos diretos")
        real = os.path.realpath(os.path.expanduser(bruto))
        for proibido in CAMINHOS_PROIBIDOS:
            if real.startswith(proibido.rstrip("/")):
                raise ValueError(f"caminho proibido: {proibido}")
        if not any(real == r or real.startswith(r + os.sep) for r in self.roots):
            raise ValueError("caminho fora das raízes permitidas (" + ", ".join(self.roots) + ")")
        return real

    def _ler_arquivo(self, caminho: str, limite_chars: int = 4000) -> dict:
        real = self._resolver_caminho(caminho)
        p = Path(real)
        if not p.is_file():
            return {"sucesso": False, "erro": f"arquivo não encontrado: {caminho}"}
        limite = max(100, min(int(limite_chars or 4000), 20000))
        texto = p.read_text(encoding="utf-8", errors="replace")
        return {"sucesso": True, "caminho": real, "conteudo": texto[:limite],
                "tamanho_total": len(texto), "truncado": len(texto) > limite}

    def _escrever_arquivo(self, caminho: str, conteudo: str) -> dict:
        real = self._resolver_caminho(caminho)
        p = Path(real)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(str(conteudo), encoding="utf-8")
        return {"sucesso": True, "caminho": real,
                "mensagem": f"Arquivo salvo em {real} ({len(str(conteudo))} chars)"}

    def _listar_diretorio(self, caminho: str, recursivo: bool = False) -> dict:
        real = self._resolver_caminho(caminho)
        p = Path(real)
        if not p.is_dir():
            return {"sucesso": False, "erro": f"diretório não encontrado: {caminho}"}
        itens = []
        if recursivo:
            for raiz, dirs, arquivos in os.walk(real):
                dirs[:] = [d for d in dirs if not d.startswith(".") and d != "__pycache__"]
                for nome in sorted(arquivos):
                    itens.append(os.path.relpath(os.path.join(raiz, nome), real))
                    if len(itens) >= 200: break
                if len(itens) >= 200: break
        else:
            for filho in sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
                if filho.name.startswith(".") or filho.name == "__pycache__":
                    continue
                itens.append(filho.name + ("/" if filho.is_dir() else ""))
                if len(itens) >= 200: break
        return {"sucesso": True, "caminho": real, "itens": itens, "total": len(itens)}

    def _executar_comando(self, comando: str, cwd: str | None = None) -> dict:
        cmd = str(comando or "").strip()
        if not cmd:
            return {"sucesso": False, "erro": "comando vazio"}
        if any(m in cmd for m in _METACARACTERES_SHELL):
            return {"sucesso": False, "erro": "encadeamento/redirecionamento de shell bloqueado; use um comando simples"}
        try:
            partes = shlex.split(cmd, posix=(os.name != "nt"))
        except ValueError as e:
            return {"sucesso": False, "erro": f"comando inválido: {e}"}
        if not partes:
            return {"sucesso": False, "erro": "comando vazio"}
        binario = os.path.basename(partes[0]).lower().removesuffix(".exe")
        if binario not in COMANDOS_PERMITIDOS:
            return {"sucesso": False, "erro": f"comando '{binario}' fora da allowlist: {sorted(COMANDOS_PERMITIDOS)}"}
        diretorio = self._resolver_caminho(cwd) if cwd else self.roots[0]
        try:
            proc = subprocess.run(partes, cwd=diretorio, capture_output=True, text=True, timeout=60, shell=False)
        except FileNotFoundError:
            return {"sucesso": False, "erro": f"binário não encontrado: {partes[0]}"}
        except subprocess.TimeoutExpired:
            return {"sucesso": False, "erro": "comando expirou (60s)"}
        return {"sucesso": proc.returncode == 0, "codigo_saida": proc.returncode,
                "stdout": (proc.stdout or "")[:4000], "stderr": (proc.stderr or "")[:2000]}

    def _executar_python(self, codigo: str | None = None, caminho: str | None = None) -> dict:
        if caminho:
            real = self._resolver_caminho(caminho)
            if not Path(real).is_file():
                return {"sucesso": False, "erro": f"script não encontrado: {caminho}"}
            try:
                proc = subprocess.run([sys.executable, real], cwd=str(Path(real).parent), capture_output=True, text=True, timeout=60)
            except subprocess.TimeoutExpired:
                return {"sucesso": False, "erro": "script expirou (60s)"}
            return {"sucesso": proc.returncode == 0, "codigo_saida": proc.returncode,
                    "stdout": (proc.stdout or "")[:4000], "stderr": (proc.stderr or "")[:2000]}
        if codigo:
            from core.executor_sandbox import executar_codigo
            res = executar_codigo(str(codigo), timeout=15)
            return {"sucesso": bool(res.get("sucesso")),
                    "stdout": str(res.get("output") or "")[:4000],
                    "stderr": str(res.get("erro") or "")[:2000],
                    "codigo_saida": res.get("codigo_saida", -1)}
        return {"sucesso": False, "erro": "informe 'codigo' ou 'caminho'"}

    def _pesquisar(self, query: str) -> dict:
        if not str(query or "").strip():
            return {"sucesso": False, "erro": "query vazia"}
        from core.kael_search import search
        res = search(str(query), max_results=5)
        if isinstance(res, dict):
            return {"sucesso": bool(res.get("success", res.get("sucesso", True))), "resultado": res}
        return {"sucesso": True, "resultado": res}

    def _memoria_salvar(self, chave: str, conteudo: str, categoria: str = "agente") -> dict:
        from scripts.aprendizado_kael import salvar_aprendizado
        salvar_aprendizado(str(categoria or "agente"), str(chave), str(conteudo))
        return {"sucesso": True, "mensagem": f"Memória salva: {chave}"}

    def _memoria_buscar(self, chave: str) -> dict:
        from scripts.aprendizado_kael import buscar_aprendizado
        valor = buscar_aprendizado(str(chave))
        return {"sucesso": True, "chave": chave, "conteudo": valor or "", "encontrado": bool(valor)}

    def _validar_codigo(self, caminho: str) -> dict:
        real = self._resolver_caminho(caminho)
        from core.verifier import verificar_codigo_sandbox
        res = verificar_codigo_sandbox(real)
        return {"sucesso": True, "verificado": bool(res.get("verified")), "detalhes": res}

    def _raspar_web_avancado(self, url: str) -> dict:
        from core.obscura_scraper import raspar_url
        return raspar_url(str(url))

    def _build_specs(self) -> list:
        return [
            ToolSpec("ler_arquivo", "Lê o conteúdo de um arquivo dentro das pastas permitidas.",
                     {"type": "object", "properties": {"caminho": {"type": "string", "description": "Caminho do arquivo (~ permitido)"}, "limite_chars": {"type": "integer", "description": "Máximo de caracteres (padrão 4000)"}}, "required": ["caminho"]}, "read", self._ler_arquivo),
            ToolSpec("escrever_arquivo", "Cria ou sobrescreve um arquivo com o conteúdo exato pedido.",
                     {"type": "object", "properties": {"caminho": {"type": "string"}, "conteudo": {"type": "string"}}, "required": ["caminho", "conteudo"]}, "write", self._escrever_arquivo),
            ToolSpec("listar_diretorio", "Lista arquivos e subpastas de um diretório permitido.",
                     {"type": "object", "properties": {"caminho": {"type": "string"}, "recursivo": {"type": "boolean", "description": "Incluir subpastas (padrão false)"}}, "required": ["caminho"]}, "read", self._listar_diretorio),
            ToolSpec("executar_comando", "Executa um comando simples da allowlist (python, pip, git, ls, dir, cat, echo...) sem shell. Nunca use ; && | >.",
                     {"type": "object", "properties": {"comando": {"type": "string"}, "cwd": {"type": "string", "description": "Diretório de trabalho (opcional)"}}, "required": ["comando"]}, "execute", self._executar_comando),
            ToolSpec("executar_python", "Executa código Python em sandbox (param 'codigo') ou um script existente (param 'caminho').",
                     {"type": "object", "properties": {"codigo": {"type": "string"}, "caminho": {"type": "string"}}, "required": []}, "execute", self._executar_python),
            ToolSpec("pesquisar", "Busca informação: RAG local híbrido -> web -> APIs -> LLMs.",
                     {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}, "network", self._pesquisar),
            ToolSpec("memoria_salvar", "Salva um aprendizado/nota na memória de longo prazo.",
                     {"type": "object", "properties": {"chave": {"type": "string"}, "conteudo": {"type": "string"}, "categoria": {"type": "string"}}, "required": ["chave", "conteudo"]}, "write", self._memoria_salvar),
            ToolSpec("memoria_buscar", "Recupera um aprendizado/nota da memória pela chave.",
                     {"type": "object", "properties": {"chave": {"type": "string"}}, "required": ["chave"]}, "read", self._memoria_buscar),
            ToolSpec("validar_codigo", "Valida um arquivo de código (.py/.gd/.lua/.luau) sem usar LLM.",
                     {"type": "object", "properties": {"caminho": {"type": "string"}}, "required": ["caminho"]}, "read", self._validar_codigo),
            ToolSpec("raspar_web_avancado", "Raspa sites complexos (JS) usando motor Rust leve. Use quando 'pesquisar' falhar em sites dinâmicos.",
                     {"type": "object", "properties": {"url": {"type": "string", "description": "URL completa (https://...)"}}, "required": ["url"]}, "network", self._raspar_web_avancado),
        ]

    def specs(self) -> list:
        return list(self._specs.values())

    def nomes(self) -> list:
        return list(self._specs.keys())

    def openai_tools(self) -> list:
        return [{"type": "function", "function": {"name": s.name, "description": s.description, "parameters": s.parameters}} for s in self._specs.values()]

    def executar(self, nome: str, args: dict) -> dict:
        spec = self._specs.get(str(nome or "").strip())
        if spec is None:
            return {"sucesso": False, "erro": f"ferramenta '{nome}' não existe. Disponíveis: {self.nomes()}"}
        if not isinstance(args, dict):
            return {"sucesso": False, "erro": "argumentos inválidos (esperado objeto)"}
        guarda = validar_subtask(f"{nome} {json.dumps(args, ensure_ascii=False)}")
        if not guarda.get("ok"):
            return {"sucesso": False, "erro": f"bloqueado pelo tool_guard: {guarda.get('erro')}"}
        try:
            res = spec.handler(**args)
            return res if isinstance(res, dict) else {"sucesso": True, "resultado": res}
        except TypeError as e:
            return {"sucesso": False, "erro": f"argumentos inválidos para {nome}: {e}"}
        except Exception as e:
            return {"sucesso": False, "erro": f"{type(e).__name__}: {e}"}
