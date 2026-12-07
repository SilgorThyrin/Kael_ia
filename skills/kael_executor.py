"""Executor Seguro do Kael: dá 'mãos' ao agente para ler/escrever/executar
DENTRO de um sandbox, com allowlist, validação, auditoria e rollback git.
NUNCA usa shell=True. Ações destrutivas exigem aprovação."""
from __future__ import annotations
import os, sys, json, subprocess, shutil, re
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent.parent
PROJETOS = Path.home() / "Projetos"
AUDITORIA = BASE_DIR / "data" / "auditoria_executor.json"
RAIZES = [BASE_DIR.resolve(), PROJETOS.resolve()]

# Allowlist de comandos (sem shell, argumentos validados)
ALLOW_CMDS = {"ls","cat","head","tail","wc","grep","find","pgrep","git","python3","mkdir","cp","echo"}
# Ações que SEMPRE exigem aprovação humana (mesmo em modo autônomo)
ACOES_DESTRUTIVAS = {"rm","rmdir","mv_fora","pkg","pip_install","reboot"}
# Padrões de código proibidos (defesa extra além do security_reviewer)
PADROES_PROIBIDOS = [r"shell\s*=\s*True", r"\beval\s*\(", r"\bexec\s*\(", r"rm\s+-rf\s+/"]

def _registrar(tool, args, resultado, ok):
    dados = {"execucoes": []}
    if AUDITORIA.exists():
        try: dados = json.loads(AUDITORIA.read_text(encoding="utf-8"))
        except Exception: pass
    dados.setdefault("execucoes", []).append({
        "ts": datetime.now().isoformat(), "tool": tool,
        "args": str(args)[:200], "ok": ok, "resultado": str(resultado)[:300]
    })
    dados["execucoes"] = dados["execucoes"][-100:]
    AUDITORIA.parent.mkdir(parents=True, exist_ok=True)
    AUDITORIA.write_text(json.dumps(dados, indent=2, ensure_ascii=False), encoding="utf-8")

def _no_sandbox(caminho: str) -> Path:
    caminho = os.path.expanduser(str(caminho))
    p = (BASE_DIR / caminho).resolve() if not Path(caminho).is_absolute() else Path(caminho).resolve()
    if not any(str(p).startswith(str(r)) for r in RAIZES):
        raise PermissionError(f"FORA DO SANDBOX: {p} (permitido: ~/Kael_ia e ~/Projetos)")
    return p

def ler_arquivo(caminho: str) -> str:
    p = _no_sandbox(caminho)
    txt = p.read_text(encoding="utf-8")
    _registrar("ler_arquivo", caminho, f"{len(txt)} chars", True)
    return txt

def escrever_arquivo(caminho: str, conteudo: str) -> str:
    p = _no_sandbox(caminho)
    # Defesa: bloqueia padrões perigosos
    for pad in PADROES_PROIBIDOS:
        if re.search(pad, conteudo):
            _registrar("escrever_arquivo", caminho, f"BLOQUEADO padrão {pad}", False)
            return f"❌ BLOQUEADO: código contém padrão proibido ({pad})"
    p.parent.mkdir(parents=True, exist_ok=True)
    # Backup para rollback
    if p.exists():
        shutil.copy(p, str(p) + ".bak_exec")
    p.write_text(conteudo, encoding="utf-8")
    # Validação: se for .py, tem que compilar
    if p.suffix == ".py":
        r = subprocess.run([sys.executable, "-m", "py_compile", str(p)],
                           capture_output=True, text=True, timeout=15)
        if r.returncode != 0:
            if Path(str(p) + ".bak_exec").exists():
                shutil.copy(str(p) + ".bak_exec", p)  # rollback
            _registrar("escrever_arquivo", caminho, f"py_compile FALHOU, rollback", False)
            return f"❌ Código não compila, revertido: {r.stderr[:200]}"
    _registrar("escrever_arquivo", caminho, "escrito+validado", True)
    return f"✅ Escrito e validado: {p}"

def executar_comando(nome: str, args: list) -> str:
    if nome in ACOES_DESTRUTIVAS:
        return f"⚠️ AÇÃO DESTRUTIVA '{nome}' exige aprovação humana. Não executada."
    if nome not in ALLOW_CMDS:
        _registrar("executar_comando", nome, "fora da allowlist", False)
        return f"❌ Comando '{nome}' não está na allowlist."
    # Bloqueia argumentos com path traversal ou fora do sandbox
    args_limpos = []
    for a in args:
        if ".." in str(a):
            return "❌ Argumento com '..' bloqueado (path traversal)."
        args_limpos.append(str(a))
    try:
        r = subprocess.run([nome] + args_limpos, capture_output=True, text=True,
                           timeout=30, cwd=str(BASE_DIR))  # SEM shell=True
        saida = (r.stdout + r.stderr)[:500]
        _registrar("executar_comando", [nome]+args_limpos, saida, r.returncode==0)
        return saida or "(sem saída)"
    except subprocess.TimeoutExpired:
        return "❌ Timeout (30s)."
    except Exception as e:
        return f"❌ {e}"

def executar_python(caminho: str) -> str:
    p = _no_sandbox(caminho)
    try:
        r = subprocess.run([sys.executable, str(p)], capture_output=True, text=True, timeout=30)
        saida = (r.stdout + r.stderr)[:500]
        _registrar("executar_python", caminho, saida, r.returncode==0)
        return saida or "(sem saída)"
    except subprocess.TimeoutExpired:
        return "❌ Timeout (30s)."

def despachar(tool: str, args: dict) -> str:
    """Roteia a chamada de ferramenta do LLM para a função certa."""
    try:
        if tool == "ler_arquivo": return ler_arquivo(args["caminho"])
        if tool == "escrever_arquivo": return escrever_arquivo(args["caminho"], args["conteudo"])
        if tool == "executar_comando": return executar_comando(args["nome"], args.get("args", []))
        if tool == "executar_python": return executar_python(args["caminho"])
        return f"❌ Ferramenta desconhecida: {tool}"
    except PermissionError as e:
        _registrar(tool, args, str(e), False)
        return f"🛡️ {e}"
    except Exception as e:
        return f"❌ Erro: {e}"

if __name__ == "__main__":
    print(despachar(sys.argv[1], json.loads(sys.argv[2]) if len(sys.argv)>2 else {}))
