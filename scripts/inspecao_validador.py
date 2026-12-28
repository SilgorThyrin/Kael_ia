import os
import re
import json
import py_compile
import subprocess
from datetime import datetime

BASE_PROJETOS = os.path.expanduser("~/Projetos")
EXTENSOES_ALVO = {".gd", ".lua", ".luau", ".py", ".tscn", ".json"}


def inspecionar_projeto(nome_projeto=None, base_dir=BASE_PROJETOS):
    """Lista estrutura, scripts e arquivos existentes para evitar sobrescrita cega."""
    alvo = os.path.join(base_dir, nome_projeto) if nome_projeto else base_dir
    if not os.path.exists(alvo):
        return {"ok": False, "erro": f"Caminho não encontrado: {alvo}", "arquivos": []}

    arquivos = []
    for raiz, dirs, files in os.walk(alvo):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d != "__pycache__"]
        for f in sorted(files):
            ext = os.path.splitext(f)[1].lower()
            if ext not in EXTENSOES_ALVO:
                continue
            caminho = os.path.join(raiz, f)
            rel = os.path.relpath(caminho, base_dir)
            try:
                stat = os.stat(caminho)
                with open(caminho, "r", encoding="utf-8", errors="ignore") as fp:
                    linhas = sum(1 for _ in fp)
                arquivos.append({
                    "relativo": rel,
                    "ext": ext,
                    "linhas": linhas,
                    "bytes": stat.st_size,
                    "modificado": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M")
                })
            except OSError:
                continue

    return {
        "ok": True,
        "alvo": alvo,
        "total_arquivos": len(arquivos),
        "arquivos": arquivos
    }


def verificar_sobrescrita(caminho_destino):
    """Retorna metadados se o arquivo já existir antes de salvar."""
    caminho = os.path.expanduser(caminho_destino)
    if not os.path.exists(caminho):
        return {"existe": False, "caminho": caminho}
    with open(caminho, "r", encoding="utf-8", errors="ignore") as fp:
        linhas = sum(1 for _ in fp)
    return {
        "existe": True,
        "caminho": caminho,
        "linhas_atuais": linhas,
        "tamanho_bytes": os.path.getsize(caminho)
    }


def _validar_python(caminho):
    try:
        py_compile.compile(caminho, doraise=True)
        return {"ok": True, "erros": [], "avisos": []}
    except py_compile.PyCompileError as e:
        return {"ok": False, "erros": [str(e)], "avisos": []}


def _validar_gdscript(caminho):
    erros = []
    avisos = []
    with open(caminho, "r", encoding="utf-8", errors="ignore") as fp:
        linhas = fp.readlines()

    if not linhas:
        return {"ok": False, "erros": ["Arquivo GDScript vazio."], "avisos": []}

    usa_tab = False
    usa_espaco = False
    pilha = []
    pares = {")": "(", "]": "[", "}": "{"}

    for idx, raw in enumerate(linhas, start=1):
        # Remove comentários simples fora de strings
        linha_sem_com = re.sub(r'#.*$', '', raw).rstrip("\r\n")
        if not linha_sem_com.strip():
            continue

        indent = re.match(r'^[\t ]*', linha_sem_com).group(0)
        if "\t" in indent:
            usa_tab = True
        if " " in indent:
            usa_espaco = True

        stripped = linha_sem_com.strip()
        if re.match(r'^(func|if|elif|else|for|while|match|class)\b', stripped) and not stripped.endswith(":"):
            if not stripped.endswith("\\"):
                erros.append(f"Linha {idx}: bloco '{stripped[:30]}' sem ':' no final.")

        if re.search(r'\b(True|False|None)\b', stripped):
            avisos.append(f"Linha {idx}: literal Python detectado (use true/false/null em GDScript).")

        em_str = None
        for ch in stripped:
            if ch in ('"', "'"):
                em_str = None if em_str == ch else (ch if em_str is None else em_str)
            if em_str:
                continue
            if ch in "([{":
                pilha.append((ch, idx))
            elif ch in ")]}":
                if not pilha or pilha[-1][0] != pares[ch]:
                    erros.append(f"Linha {idx}: fechamento '{ch}' sem abertura correspondente.")
                else:
                    pilha.pop()

    if usa_tab and usa_espaco:
        erros.append("Mistura de TAB e espaços na indentação (Godot 4 rejeita).")
    if pilha:
        ch, ln = pilha[-1]
        erros.append(f"Linha {ln}: '{ch}' aberto e não fechado.")

    return {"ok": len(erros) == 0, "erros": erros, "avisos": avisos}


def _validar_luau(caminho):
    erros = []
    avisos = []

    # 1. Usa validar_luau.py existente se disponível
    for cand in [
        os.path.expanduser("~/Kael_ia/validar_luau.py"),
        os.path.expanduser("~/Kael_ia/scripts/validar_luau.py")
    ]:
        if os.path.exists(cand):
            try:
                proc = subprocess.run(
                    ["python3", cand, caminho],
                    capture_output=True, text=True, timeout=5
                )
                saida = (proc.stdout + "\n" + proc.stderr).strip()
                if proc.returncode != 0:
                    erros.append(f"validar_luau.py: {saida[:240]}")
                elif saida:
                    for ln in saida.splitlines():
                        if any(k in ln.lower() for k in ("alerta", "erro", "mismatch", "parent")):
                            avisos.append(ln.strip())
            except Exception as e:
                avisos.append(f"Falha ao executar validar_luau.py: {e}")
            break

    # 2. Checagem rápida de balanço de blocos Luau
    with open(caminho, "r", encoding="utf-8", errors="ignore") as fp:
        codigo = fp.read()

    codigo = re.sub(r'--\[\[.*?\]\]', '', codigo, flags=re.DOTALL)
    codigo = re.sub(r'--.*$', '', codigo, flags=re.MULTILINE)
    codigo = re.sub(r'(["\'])(?:\\.|(?!\1).)*\1', '""', codigo)

    if_exprs = len(re.findall(r'(?:=|return|\(|,|\{)\s*if\b', codigo))
    aberturas = max(0, len(re.findall(r'\b(function|if|for|while)\b', codigo)) - if_exprs)
    fechamentos = len(re.findall(r'\bend\b', codigo))
    repeats = len(re.findall(r'\brepeat\b', codigo))
    untils = len(re.findall(r'\buntil\b', codigo))

    if aberturas != fechamentos:
        erros.append(f"Desequilíbrio de blocos Luau: {aberturas} aberturas vs {fechamentos} 'end'.")
    if repeats != untils:
        erros.append(f"Desequilíbrio repeat/until: {repeats} 'repeat' vs {untils} 'until'.")

    return {"ok": len(erros) == 0, "erros": erros, "avisos": avisos}


def validar_antes_espelhar(caminho_arquivo):
    """Gate de validação antes de espelhar para ~/storage/shared/GodotProjetos/."""
    caminho = os.path.expanduser(caminho_arquivo)
    if not os.path.exists(caminho):
        return {"ok": False, "pode_espelhar": False, "erros": ["Arquivo não encontrado."], "avisos": []}

    ext = os.path.splitext(caminho)[1].lower()
    if ext == ".py":
        res = _validar_python(caminho)
    elif ext == ".gd":
        res = _validar_gdscript(caminho)
    elif ext in (".lua", ".luau"):
        res = _validar_luau(caminho)
    else:
        res = {"ok": True, "erros": [], "avisos": []}

    res["pode_espelhar"] = res["ok"]
    res["arquivo"] = caminho
    return res


def validar_projeto(nome_projeto=None, base_dir=BASE_PROJETOS):
    """Valida todos os scripts (.py, .gd, .lua, .luau) de um projeto ou de ~/Projetos."""
    info = inspecionar_projeto(nome_projeto=nome_projeto, base_dir=base_dir)
    if not info.get("ok"):
        return info

    validados = 0
    com_erro = []
    avisos_totais = []
    for item in info["arquivos"]:
        if item["ext"] not in {".py", ".gd", ".lua", ".luau"}:
            continue
        caminho = os.path.join(base_dir, item["relativo"])
        res = validar_antes_espelhar(caminho)
        validados += 1
        if not res["ok"]:
            com_erro.append({"arquivo": item["relativo"], "erros": res["erros"]})
        for av in res.get("avisos", []):
            avisos_totais.append(f"{item['relativo']}: {av}")

    return {
        "ok": len(com_erro) == 0,
        "alvo": info["alvo"],
        "scripts_verificados": validados,
        "com_erro": com_erro,
        "avisos": avisos_totais[:15]
    }
