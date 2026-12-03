import ast
import json
import os
import re
import time
from datetime import datetime

BASE_KAEL = os.path.expanduser("~/Kael_ia")
BASE_PROJETOS = os.path.expanduser("~/Projetos")
INDICE_PATH = os.path.join(BASE_KAEL, "data", "mapa_semantico.json")
DIARIO_PATH = os.path.join(BASE_KAEL, "data", "diario_consciencia.jsonl")
IGNORAR_DIRS = {".git", "__pycache__", "venv", ".venv", "node_modules", "sandbox_testes", "backups"}


def _extrair_simbolos_arquivo(caminho: str) -> list[str]:
    ext = os.path.splitext(caminho)[1].lower()
    try:
        with open(caminho, "r", encoding="utf-8", errors="ignore") as fp:
            src = fp.read()
    except Exception:
        return []

    simbolos = []
    if ext == ".py":
        try:
            tree = ast.parse(src)
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    simbolos.append(node.name)
        except Exception:
            simbolos.extend(re.findall(r"^(?:def|class)\s+([a-zA-Z0-9_]+)", src, flags=re.M))
    elif ext in (".lua", ".luau"):
        simbolos.extend(re.findall(r"(?:local\s+)?function\s+([a-zA-Z0-9_.:]+)", src))
    elif ext == ".gd":
        simbolos.extend(re.findall(r"^func\s+([a-zA-Z0-9_]+)", src, flags=re.M))
    return simbolos[:20]


def atualizar_mapa_semantico() -> dict:
    anterior = {}
    if os.path.exists(INDICE_PATH):
        try:
            with open(INDICE_PATH, "r", encoding="utf-8") as fp:
                anterior = json.load(fp).get("arquivos", {})
        except Exception:
            anterior = {}

    novo_mapa = {}
    for escopo, base in (("kael", BASE_KAEL), ("projetos", BASE_PROJETOS)):
        if not os.path.isdir(base):
            continue
        for raiz, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d not in IGNORAR_DIRS and not d.startswith(".")]
            for f in sorted(files):
                if not f.endswith((".py", ".lua", ".luau", ".gd")):
                    continue
                caminho = os.path.join(raiz, f)
                chave = f"{escopo}:{os.path.relpath(caminho, base)}"
                try:
                    mtime = round(os.path.getmtime(caminho), 2)
                except Exception:
                    continue
                if chave in anterior and anterior[chave].get("mtime") == mtime:
                    novo_mapa[chave] = anterior[chave]
                else:
                    novo_mapa[chave] = {
                        "mtime": mtime,
                        "simbolos": _extrair_simbolos_arquivo(caminho),
                    }

    os.makedirs(os.path.dirname(INDICE_PATH), exist_ok=True)
    tmp = INDICE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fp:
        json.dump({"atualizado_em": time.time(), "arquivos": novo_mapa}, fp, ensure_ascii=False, indent=2)
    os.replace(tmp, INDICE_PATH)
    return novo_mapa


def buscar_contexto_codigo_relevante(pergunta: str, limite: int = 4) -> str:
    tokens = {
        t for t in re.findall(r"[a-zA-Z0-9_]{3,}", (pergunta or "").lower())
        if t not in {"como", "para", "com", "que", "uma", "isso", "esse", "esta", "kael", "fazer", "criar"}
    }
    if not tokens:
        return ""

    try:
        from scripts.planejador_autonomo import ler_contexto
        proj_ativo = (ler_contexto().get("ultimo_projeto") or "Ecos_de_Aethelgard").lower()
    except Exception:
        proj_ativo = "ecos_de_aethelgard"

    mapa = atualizar_mapa_semantico()
    pontuados = []
    for chave, info in mapa.items():
        low_c = chave.lower()
        haystack = (low_c + " " + " ".join(info.get("simbolos", []))).lower()
        score = sum(2 if t in low_c else 1 for t in tokens if t in haystack)
        if score > 0:
            if proj_ativo and proj_ativo in low_c:
                score += 3
            pontuados.append((score, chave, info.get("simbolos", [])[:6]))

    pontuados.sort(key=lambda x: x[0], reverse=True)
    if not pontuados:
        return ""

    partes = []
    for _, chave, sims in pontuados[:limite]:
        chave_curta = chave if len(chave) <= 46 else chave.split(":", 1)[0] + ":.../" + os.path.basename(chave)
        s_txt = f" ({', '.join(sims[:4])})" if sims else ""
        partes.append(f"{chave_curta}{s_txt}")
    return "Arquivos relevantes: " + "; ".join(partes)


def verificar_ultimos_erros_log(max_linhas: int = 40) -> list[str]:
    erros = []
    for nome_log in ("kael_server.log", os.path.expanduser("~/llama_server.log")):
        caminho = nome_log if os.path.isabs(nome_log) else os.path.join(BASE_KAEL, nome_log)
        if not os.path.exists(caminho):
            continue
        try:
            with open(caminho, "r", encoding="utf-8", errors="ignore") as fp:
                linhas = fp.readlines()[-max_linhas:]
            for idx, ln in enumerate(linhas):
                if "Traceback" in ln or "ERROR" in ln or "Exception:" in ln:
                    resumo = ln.strip()
                    if idx + 1 < len(linhas):
                        resumo += " | " + linhas[-1].strip()
                    erros.append(f"{os.path.basename(caminho)}: {resumo[:160]}")
        except Exception:
            pass
    return erros[-3:]


def registrar_evento_consciencia(tipo: str, resumo: str, meta: dict = None) -> None:
    os.makedirs(os.path.dirname(DIARIO_PATH), exist_ok=True)
    registro = {
        "ts": datetime.now().isoformat(timespec="seconds"),
        "tipo": tipo,
        "resumo": (resumo or "")[:240],
        "meta": meta or {},
    }
    with open(DIARIO_PATH, "a", encoding="utf-8") as fp:
        fp.write(json.dumps(registro, ensure_ascii=False) + "\n")


def sintetizar_consciencia_turno(pergunta: str, max_chars: int = 420) -> str:
    blocos = []
    cod = buscar_contexto_codigo_relevante(pergunta, limite=4)
    if cod:
        blocos.append(cod)
    erros = verificar_ultimos_erros_log()
    if erros:
        blocos.append("Alertas log: " + " // ".join(erros[:2]))
    if not blocos:
        return ""
    return "[" + " | ".join(blocos) + "]"[:max_chars]


def ler_ultimos_eventos_diario(limite: int = 8) -> list[dict]:
    if not os.path.exists(DIARIO_PATH):
        return []
    eventos = []
    try:
        with open(DIARIO_PATH, "r", encoding="utf-8", errors="ignore") as fp:
            for ln in fp.readlines()[-limite:]:
                ln = ln.strip()
                if ln:
                    eventos.append(json.loads(ln))
    except Exception:
        pass
    return eventos


def formatar_estado_consciencia() -> str:
    from scripts.aprendizado_kael import listar_aprendizados
    regras = listar_aprendizados(limite=10)
    eventos = ler_ultimos_eventos_diario(limite=6)
    erros = verificar_ultimos_erros_log()

    linhas = ["**Consciência e Memória Permanente do Kael:**"]
    if regras:
        linhas.append("- **Regras aprendidas:**")
        for r in regras:
            linhas.append(f"  * [{r['categoria']}] {r['valor']} ({r['usos']}x)")
    else:
        linhas.append('- **Regras aprendidas:** nenhuma regra explícita salva ainda (use *"aprenda que ..."*).')

    if eventos:
        linhas.append("- **Diário recente:**")
        for ev in eventos[-4:]:
            linhas.append(f"  * `{ev.get('ts', '')}` [{ev.get('tipo', '')}]: {ev.get('resumo', '')}")

    if erros:
        linhas.append("- **Alertas técnicos nos logs:**")
        for err in erros:
            linhas.append(f"  * {err}")
    else:
        linhas.append("- **Logs do sistema:** limpos (0 tracebacks recentes).")

    return "\n".join(linhas)


def montar_bloco_consciencia_prompt(pergunta: str, max_chars: int = 860) -> str:
    partes = []
    try:
        from scripts.planejador_autonomo import resumo_situacional_compacto
        sit = resumo_situacional_compacto(max_chars=180)
        if sit:
            partes.append(sit)
    except Exception:
        pass

    cod = buscar_contexto_codigo_relevante(pergunta, limite=3)
    if cod:
        partes.append(cod)

    try:
        from scripts.aprendizado_kael import listar_aprendizados
        brutas = listar_aprendizados(limite=25)
        filtradas = [
            r for r in brutas
            if not str(r.get("chave", "")).startswith(("codigo:", "voz:", "ctx:", "player_musica"))
        ][:4]
        if filtradas:
            r_txt = "; ".join(r["valor"][:90] for r in filtradas)
            partes.append("Regras do usuario: " + r_txt)
    except Exception:
        pass

    erros = verificar_ultimos_erros_log()
    if erros:
        partes.append("Alerta log: " + erros[-1][:120])

    if not partes:
        return ""
    return "\n\nCONSCIÊNCIA OPERACIONAL ATUAL:\n" + "\n".join(partes)[:max_chars]


def extrair_e_agendar_sugestao_ia(msg_usuario: str, resp_ia: str) -> dict | None:
    from scripts.planejador_autonomo import definir_acao_pendente
    texto = (resp_ia or "").strip()
    if not texto:
        return None
    low = texto.lower()
    cauda = low[-420:]

    # 1. Sugestão de gerar/criar serviço Luau (ex.: MountService, FastTravelService)
    m_srv = re.search(r"\b([A-Z][a-zA-Z0-9_]*Service)\b", texto)
    if m_srv and any(v in cauda for v in ("boilerplate", "modelo", "esqueleto", "gerar", "criar", "implementar", "luau")):
        srv = m_srv.group(1)
        acao = definir_acao_pendente("gerar_servico_luau", srv, f"Gerar {srv}.lua em Luau estrito + Knit", projeto="Ecos_de_Aethelgard")
        registrar_evento_consciencia("sugestao_armada", f"Ação pendente: gerar {srv}.lua")
        return acao

    # 2. Sugestão de preparar/validar/sincronizar projeto
    if any(k in cauda for k in ("preparar projeto", "validar projeto", "sincronizar", "enfileirar")):
        acao = definir_acao_pendente("pipeline_preparo", "Ecos_de_Aethelgard", "Validar e preparar Ecos_de_Aethelgard", projeto="Ecos_de_Aethelgard")
        registrar_evento_consciencia("sugestao_armada", "Ação pendente: pipeline_preparo")
        return acao

    # 3. Sugestão de auditoria ou diagnóstico de logs
    if any(k in cauda for k in ("auditar", "varredura", "verificar logs", "traceback")):
        acao = definir_acao_pendente("diagnosticar_log", "kael_server.log", "Diagnosticar logs e auditoria")
        registrar_evento_consciencia("sugestao_armada", "Ação pendente: diagnosticar_log")
        return acao

    return None
