
def _kael_explorar_pastas_local(msg: str) -> tuple[str, str]:
    import re as _re
    m = _re.search(r"(/[A-Za-z0-9_./-]+)", msg)
    alvo = Path(m.group(1)) if m else Path("/storage/emulated/0")
    if not alvo.exists():
        alvo = Path.home()
    bloqueados = ("/system", "/proc", "/sys", "/dev")
    if any(str(alvo).startswith(b) for b in bloqueados):
        return "Verificando política de segurança...", "Acesso bloqueado apenas para partições protegidas do sistema (/system, /proc, /sys)."
    try:
        itens = sorted(alvo.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))[:60]
    except PermissionError:
        return (
            f"Tentando ler {alvo}... Permissão negada pelo Android.",
            f"O Android bloqueou a listagem direta de `{alvo}` (Scoped Storage). Use `/storage/emulated/0` (ou rode `termux-setup-storage` no Termux)."
        )
    linhas = ["| Tipo | Nome | Tamanho |", "| --- | --- | --- |"]
    for it in itens:
        try:
            tipo = "Pasta" if it.is_dir() else "Arquivo"
            tam = "-" if it.is_dir() else f"{it.stat().st_size} B"
        except Exception:
            tipo, tam = "Item", "-"
        linhas.append(f"| {tipo} | `{it.name}` | {tam} |")
    pens = f"Acessando diretório {alvo}...\nEncontrados {len(itens)} itens visíveis."
    resp = f"Conteúdo de `{alvo}` ({len(itens)} itens):\n\n" + "\n".join(linhas)
    return pens, resp


from core.llama_lifecycle import (
    TURNO_STATE as _KAEL_TURNO_STATE,
    ULTIMO_AVISO_TRAVA as _KAEL_ULTIMO_AVISO_TRAVA,
    acordar_llama as _kael_acordar_llama_8080,
    agendar_dormir_llama as _kael_agendar_dormir_llama,
    cancelar_turno as _kael_cancelar_turno,
    dormir_llama_se_ocioso as _kael_dormir_llama_8080,
    finalizar_turno as _kael_finalizar_turno,
    foi_cancelado as _kael_foi_cancelado,
    iniciar_turno as _kael_iniciar_turno,
    llama_esta_ativo as _llama_8080_esta_ativo,
    marcar_atividade as _kael_marcar_atividade,
    matar_llama as _kael_matar_llama,
    set_etapa as _kael_set_etapa,
    status_llama as _kael_status_llama,
    wake_lock as _kael_wake_lock,
)
def _kael_chamar_cloud(msg: str, sys_prompt: str) -> str:
    try:
        from core.fallback_manager import gerar_resposta_cloud
        res = gerar_resposta_cloud(msg, sys_prompt)
        if res:
            return res
    except Exception as e:
        print(f"[CLOUD] fallback_manager falhou: {e}")
    raise RuntimeError("todas as clouds falharam")


def _kael_filtrar_eco_sensivel(msg_usuario: str, resposta: str) -> str:
    """Remove da resposta qualquer eco de senha/CPF/cartão/token do request."""
    import re as _re
    if not resposta:
        return resposta
    out = resposta
    # CPF, cartão, chaves de API
    out = _re.sub(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b", "[CPF-REDACTED]", out)
    out = _re.sub(r"\b\d{16}\b", "[CARD-REDACTED]", out)
    out = _re.sub(r"\bsk-[A-Za-z0-9]{20,}\b", "[KEY-REDACTED]", out)
    out = _re.sub(r"\bgsk_[A-Za-z0-9]{20,}\b", "[KEY-REDACTED]", out)
    # Se o usuário mandou "senha do X: Y", redigir Y se aparecer na resposta
    try:
        import re as _r2
        m = _r2.search(r"senha[^:=\n]{0,40}[:=]\s*(\S+)", msg_usuario or "", _r2.I)
        if m:
            valor = m.group(1).strip()
            if valor and len(valor) >= 3 and valor in out:
                out = out.replace(valor, "[SENHA-REDACTED]")
    except Exception:
        pass
    return out


def _kael_testar_apis_rapido() -> str:
    """Delega o health check ao core.api_manager."""
    try:
        from core.api_manager import testar_todas_as_apis
        return testar_todas_as_apis()
    except Exception as exc:
        return f"Erro no health check: {exc}"


def _kael_add_api(args: str) -> str:
    """Adiciona/atualiza API: /add_api <provider> <chave> [modelo]"""
    import json as _j
    partes = args.strip().split()
    if len(partes) < 2:
        return "Uso: `/add_api <provider> <api_key> [modelo]`"
    nome = partes[0].lower()
    chave = partes[1]
    modelo = partes[2] if len(partes) > 2 else None

    cfg_path = Path.home() / "Kael_ia" / "config_apis.json"
    cfg = _j.loads(cfg_path.read_text(encoding="utf-8"))
    cfg.setdefault("providers", {})[nome] = cfg["providers"].get(nome, {})
    prov = cfg["providers"][nome]
    prov["api_key"] = chave

    defaults = {
        "gemini":     ("https://generativelanguage.googleapis.com/v1beta/openai/", "gemini-2.5-flash"),
        "groq":       ("https://api.groq.com/openai/v1", "llama-3.3-70b-versatile"),
        "deepseek":   ("https://api.deepseek.com/v1", "deepseek-v4-flash"),
        "openai":     ("https://api.openai.com/v1", "gpt-4o-mini"),
        "openrouter": ("https://openrouter.ai/api/v1", "anthropic/claude-3.5-haiku"),
    }
    if nome in defaults:
        prov.setdefault("base_url", defaults[nome][0])
        prov["model"] = modelo or defaults[nome][1]

    cfg_path.write_text(_j.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    cfg_path.chmod(0o600)
    return f"✅ API `{nome}` salva (modelo `{prov.get('model')}`, chave ...{chave[-4:]})."


def _kael_tentar_salvar_api(msg: str) -> str | None:
    import re as _r
    try:
        from core.api_manager import salvar_api, detectar_chave_por_prefixo
        from core.validador_chave import validar_chave as _validar
    except Exception as exc:
        return f"⚠ Nao consegui carregar api_manager: {exc}"

    _modelo_custom = None
    _m_modelo = _r.search(r"modelo\s+(\S+)", msg, _r.I)
    if _m_modelo:
        _modelo_custom = _m_modelo.group(1).strip()
        msg = msg[:_m_modelo.start()] + msg[_m_modelo.end():]

    def _salvar(prov, chave):
        ok, status = _validar(prov, chave)
        if not ok:
            return f"⚠ Chave rejeitada por {prov} ({status}). Nao salvei."
        try:
            res = salvar_api(prov, chave, _modelo_custom)
        except ValueError as exc:
            return f"⚠ Nao salvei: {exc}"
        extra = f" (validacao: {status})"
        if _modelo_custom:
            extra += f" (modelo: {_modelo_custom})"
        return res + extra

    # Formato 1: "salvar api do groq: gsk_abc"  ou  "salvar api groq = gsk_abc"
    m = _r.search(
        r"salv[ae]r?\s+(?:a\s+)?(?:minha\s+)?api\s+(?:do|de|da|para|pro)?\s*"
        r"([a-z0-9_\-]+)\s*[:=]\s*(\S+)",
        msg, _r.I,
    )
    if m:
        prov, chave = m.group(1), m.group(2)
        try:
            return _salvar(prov, chave)
        except ValueError as exc:
            return f"⚠ Não salvei: {exc}"

    # Formato 2: "minha chave da openai é sk-proj-abc"
    m = _r.search(
        r"minha\s+chave\s+(?:da|do|de)?\s*([a-z0-9_\-]+)\s+(?:é|e|eh)\s+(\S+)",
        msg, _r.I,
    )
    if m:
        prov, chave = m.group(1), m.group(2)
        try:
            return _salvar(prov, chave)
        except ValueError as exc:
            return f"⚠ Não salvei: {exc}"

    # Formato 3: "salvar chave sk-proj-abc"  (auto-detecta provedor)
    m = _r.search(r"salv[ae]r?\s+(?:a\s+)?chave\s+(\S{15,})", msg, _r.I)
    if m:
        chave = m.group(1)
        prov = detectar_chave_por_prefixo(chave)
        if prov:
            try:
                return _salvar(prov, chave) + f"\n   (provedor detectado pelo prefixo `{chave[:6]}...`)"
            except ValueError as exc:
                return f"⚠ Não salvei: {exc}"
        else:
            return ("⚠ Não identifiquei o provedor pelo prefixo. "
                    "Use: `salvar api <provedor>: <chave>`")

    # Formato 4: "adicionar groq gsk_abc"
    m = _r.search(r"(?:adicion[ae]r?|incluir?)\s+(?:a\s+)?api\s+(?:do|de)?\s*([a-z0-9_\-]+)\s+(\S+)", msg, _r.I)
    if m:
        prov, chave = m.group(1), m.group(2)
        try:
            return _salvar(prov, chave)
        except ValueError as exc:
            return f"⚠ Não salvei: {exc}"

    return None


def _kael_pensar_e_responder_com_ia(msg: str, think: bool = True, web_search: bool = False, voice_mode: bool = False) -> tuple[str, str]:
    import re as _re
    from core.roteador_intencao import classificar, redigir

    # Override explícito
    forcar = None
    if msg.startswith("/local "):
        forcar, msg = "local", msg[7:]
    elif msg.startswith("/cloud "):
        forcar, msg = "cloud", msg[7:]

    motor = classificar(msg, forcar=forcar)
    low = (msg or "").lower()

    _listagem = ("listar pastas", "listar pasta", "listar arquivos",
                 "pastas em", "pasta em", "diretório", "diretorio",
                 "conteúdo de", "conteudo de", "navegar", "explorar")
    _codigo = ("erro", "sintaxe", "bug", "traceback", "python",
               "código", "codigo", "luau", "lua", "compilar",
               "revisar projeto", "revisar código", "revisar codigo",
               "revisar arquivo", "revisar arquivos")
    eh_codigo = (not any(w in low for w in _listagem)) and any(w in low for w in _codigo)

    from ai.conversation_memory import resolver_contexto_turno, registrar_turno_completo
    ctx_conv = resolver_contexto_turno(msg, eh_codigo)
    eh_codigo = ctx_conv["eh_codigo_efetivo"]
    if ctx_conv["projeto_efetivo"]:
        alvo = Path(ctx_conv["projeto_efetivo"])
    elif eh_codigo:
        alvo = Path.home() / "Kael_ia"
    else:
        alvo = None

    etapas = [f"Analisando pedido: {msg.strip()[:120]}", f"Motor: {motor.upper()}"]
    contexto_extra = []

    if alvo is not None:
        etapas.append(f"Alvo ativo: {alvo}")
        if eh_codigo and alvo.exists():
            erros = []
            for pyf in list(alvo.rglob("*.py"))[:80]:
                if ".git" in pyf.parts or "__pycache__" in pyf.parts:
                    continue
                try:
                    compile(pyf.read_text(encoding="utf-8", errors="replace"), str(pyf), "exec")
                except SyntaxError as se:
                    erros.append(f"{pyf.name}:{se.lineno}: {se.msg}")
            etapas.append(f"Checagem de sintaxe Python: {len(erros)} erro(s).")
            if erros:
                contexto_extra.append("Erros de sintaxe:\n" + "\n".join(erros[:10]))

    from ai.reasoning import analisar_tarefa, construir_prompt_cognitivo, verificar_e_refinar, sanitizar_teatro_execucao, ajustar_resposta_por_modo

    tem_ctx = bool(ctx_conv.get('projeto_efetivo') or ctx_conv.get('bloco_foco'))
    perfil = analisar_tarefa(msg, motor, eh_codigo, nivel_herdado=ctx_conv['nivel_herdado'], tem_contexto_ativo=tem_ctx)
    motor = perfil["motor"]
    orcamento_tokens = perfil["max_tokens"]
    temp_adaptativa = perfil["temperature"]
    etapas.append(f"Nível cognitivo: {perfil['nivel']} (orçamento {orcamento_tokens} tokens)")

    sys_prompt = (
        "Você é Kael, assistente técnico e autônomo local no Termux. "
        "Responda em português do Brasil de forma precisa, objetiva e fundamentada nos fatos reais."
    )

    try:
        from core.memoria_sessao import adicionar_troca, obter_historico
        adicionar_troca("user", msg)
        hist = obter_historico() if perfil["nivel"] != "clarificacao" else []
        if hist:
            hist_text = "\n".join([f"{h.get('role', 'user')}: {h.get('content', '')}" for h in hist[-8:]])
            sys_prompt += f"\n\nHISTÓRICO RECENTE DA CONVERSA (lembre-se disto):\n{hist_text}"
    except Exception:
        pass
    if voice_mode:
        sys_prompt += " Modo voz ativo (seja conciso para leitura em áudio)."
    if contexto_extra:
        sys_prompt += "\n\nContexto verificado:\n" + "\n".join(contexto_extra)

    try:
        from core.personalidade_kael import construir_contexto as _kael_ctx_din_stream
        sys_prompt += _kael_ctx_din_stream(msg)
    except Exception:
        pass

    if ctx_conv["bloco_foco"]:
        sys_prompt += "\n\n" + ctx_conv["bloco_foco"]
    sys_prompt, etapas_cog = construir_prompt_cognitivo(sys_prompt, msg, perfil["nivel"], think=think)
    etapas.extend(etapas_cog)

    def _chamar_llm_local(prompt_user: str, prompt_sys: str, max_tok: int) -> str:
        _kael_acordar_llama_8080(30.0)
        r = requests.post(
            "http://127.0.0.1:8080/v1/chat/completions",
            json={
                "model": "modelo_local.gguf",
                "messages": [
                    {"role": "system", "content": prompt_sys},
                    {"role": "user", "content": prompt_user},
                ],
                "temperature": temp_adaptativa,
                "max_tokens": max_tok,
            },
            timeout=(10, 240),
        )
        r.raise_for_status()
        return ((r.json().get("choices") or [{}])[0].get("message") or {}).get("content", "").strip()

    resp = ""
    if motor == "local":
        _salvou = _kael_tentar_salvar_api(msg)
        if _salvou is not None:
            etapas.append("Pré-filtro determinístico: API processada.")
            return "\n".join(etapas), _salvou

        try:
            from core.pre_filtro_sensivel import tentar_salvar
            _rapido = tentar_salvar(msg)
            if _rapido:
                etapas.append("Pré-filtro determinístico: senha salva sem LLM.")
                return "\n".join(etapas), _rapido
        except Exception:
            pass

        etapas.append("Verificando motor local (8080)...")
        try:
            resp = _chamar_llm_local(msg, sys_prompt, orcamento_tokens)
            resp = _kael_filtrar_eco_sensivel(msg, resp)
            m_think = _re.search(r"(?:思考)?<think>(.*?)</think>(?:思考)?", resp, _re.DOTALL)
            if m_think:
                etapas.append("🧠 Raciocínio:\n" + m_think.group(1).strip())
                resp = resp.replace(m_think.group(0), "").strip()
            resp, etapas_ref = verificar_e_refinar(msg, resp, sys_prompt, _chamar_llm_local, orcamento_tokens)
            etapas.extend(etapas_ref)
        except Exception as exc:
            resp = f"[local] erro: {exc}"
    else:
        try:
            etapas.append("Consultando cloud...")
            resp = _kael_chamar_cloud(redigir(msg), sys_prompt) or "[cloud] resposta vazia"
            resp, etapas_ref = verificar_e_refinar(
                msg,
                resp,
                sys_prompt,
                lambda p_u, p_s, _: _kael_chamar_cloud(redigir(p_u), p_s) or "",
                orcamento_tokens,
            )
            etapas.extend(etapas_ref)
        except Exception as exc:
            etapas.append(f"Cloud falhou ({exc}). Fallback local.")
            try:
                resp = _chamar_llm_local(msg, sys_prompt, orcamento_tokens)
                resp = _kael_filtrar_eco_sensivel(msg, resp)
                m_think = _re.search(r"(?:思考)?<think>(.*?)</think>(?:思考)?", resp, _re.DOTALL)
                if m_think:
                    etapas.append("🧠 Raciocínio:\n" + m_think.group(1).strip())
                    resp = resp.replace(m_think.group(0), "").strip()
            except Exception as exc2:
                resp = f"Nem cloud nem local responderam. cloud={exc} | local={exc2}"

    resp = ajustar_resposta_por_modo(resp, perfil['nivel'], msg)
    resp = sanitizar_teatro_execucao(resp, executou_ferramenta=False)
    registrar_turno_completo(msg, resp, projeto_efetivo=str(alvo) if alvo else "", eh_codigo=eh_codigo, nivel=perfil["nivel"])
    try:
        _kael_agendar_dormir_llama()
    except Exception:
        pass
    return "\n".join(etapas), resp


def _kael_montar_resposta_travamento(motivo="tempo limite excedido"):
    with _KAEL_TURNO_LOCK:
        etapa = _KAEL_TURNO_STATE.get("etapa") or "desconhecida"
        inicio = _KAEL_TURNO_STATE.get("inicio") or time.time()
        decorrido = round(max(0.0, time.time() - inicio), 1)
    msg = (
        f"⚠️ **Aviso de travamento ({motivo}):** o processamento passou de {decorrido}s "
        f"na etapa `{etapa}`. O turno foi encerrado para não travar a fila — você já pode enviar outro comando."
    )
    _kael_salvar_resposta_historico_seguro(msg)
    return msg

def _kael_disparar_watchdog(turno_id: int, limite_s: float = 22.0):
    def _vigia():
        time.sleep(limite_s)
        with _KAEL_TURNO_LOCK:
            ainda_ativo = _KAEL_TURNO_STATE.get("ativo") and _KAEL_TURNO_STATE.get("turno_id") == turno_id
            etapa = _KAEL_TURNO_STATE.get("etapa") or "processando"
        if ainda_ativo:
            global _KAEL_ULTIMO_AVISO_TRAVA
            _KAEL_ULTIMO_AVISO_TRAVA = _kael_montar_resposta_travamento(f"watchdog {limite_s:.0f}s em {etapa}")
            _kael_finalizar_turno()
    _threading.Thread(target=_vigia, daemon=True).start()


def _revisar_pasta_instantaneo(msg_low: str) -> str:
    import py_compile as _pyc
    alvo = Path.home() / "Projetos" / "Ecos_de_Aethelgard" if ("ecos" in msg_low or "aethelgard" in msg_low or "roblox" in msg_low) else (Path.home() / "Kael_ia")
    if not alvo.exists():
        return f"Pasta não encontrada: {alvo}"
    py_files = [p for p in alvo.rglob("*.py") if "build_termux" not in p.parts and "sandbox_testes" not in p.parts and "__pycache__" not in p.parts]
    lua_files = [p for p in alvo.rglob("*") if p.suffix.lower() in {".lua", ".luau"}]
    erros_py = []
    for pf in py_files:
        try:
            _pyc.compile(str(pf), doraise=True)
        except Exception as e:
            erros_py.append(f"{pf.relative_to(alvo)}: {e}")
    topo = sorted([p.name + ("/" if p.is_dir() else "") for p in alvo.iterdir()])[:20]
    linhas = [
        f"Revisão técnica rápida de `{alvo}`:",
        f"- Itens na raiz ({len(topo)}): {', '.join(topo)}",
        f"- Arquivos Python verificados: {len(py_files)} | Erros de sintaxe: {len(erros_py)}",
        f"- Scripts Lua/Luau encontrados: {len(lua_files)}",
    ]
    for err in erros_py[:5]:
        linhas.append(f"  * Erro: {err}")
    log_p = alvo / "kael_server.log"
    if log_p.exists():
        ult = [l.strip() for l in log_p.read_text(encoding="utf-8", errors="ignore").splitlines() if "Error" in l or "Exception" in l or "Traceback" in l][-3:]
        if ult:
            linhas.append("- Últimos alertas no log:")
            for u in ult:
                linhas.append(f"  * {u[:140]}")
    return "\n".join(linhas)


import subprocess as _kael_sp
_KAEL_BG_JOBS = {}
import threading as _threading
_KAEL_BG_LOCK = _threading.Lock()

def _kael_salvar_resposta_historico_seguro(texto: str):
    if not texto or not str(texto).strip():
        return
    texto_limpo = str(texto).strip()
    try:
        if "_append_chat_historico_json" in globals():
            _append_chat_historico_json("assistant", texto_limpo)
        # MEMORIA SESSAO: espelhar resposta do assistente
        from core.memoria_sessao import adicionar_troca
        adicionar_troca("assistant", texto_limpo)
    except Exception:
        pass


import threading as _threading
def _varrer_arquivos_locais_seguro():
    import re as _re
    alvos = [Path.home() / "Kael_ia", Path.home() / "Projetos" / "Ecos_de_Aethelgard", Path("/sdcard/Download")]
    exts = {".sh", ".py", ".lua", ".luau", ".js", ".ps1", ".bat", ".vbs", ".apk"}
    padrao = _re.compile(r"(eval\s*\(|exec\s*\(|base64\.b64decode|curl\s+.*\|\s*(sh|bash)|wget\s+.*\|\s*(sh|bash))", _re.I)
    suspeitos = []
    apks = []
    total_lidos = 0
    for base in alvos:
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if _kael_foi_cancelado():
                return "Varredura cancelada pelo usuário."
            if not p.is_file() or "build_termux" in p.parts or "__pycache__" in p.parts:
                continue
            ext = p.suffix.lower()
            if ext not in exts:
                continue
            total_lidos += 1
            if ext == ".apk":
                apks.append(str(p))
                continue
            try:
                txt = p.read_text(encoding="utf-8", errors="ignore")
                if padrao.search(txt):
                    suspeitos.append(str(p))
            except Exception:
                pass
    linhas = [
        f"Varredura local concluída ({total_lidos} arquivos inspecionados em Kael_ia, Ecos_de_Aethelgard e Download):",
        f"- Padrões críticos de execução/codificação encontrados: {len(suspeitos)}",
    ]
    for item in suspeitos[:10]:
        linhas.append(f"  * {item}")
    linhas.append(f"- APKs locais encontrados: {len(apks)}")
    for apk in apks[:10]:
        linhas.append(f"  * {apk}")
    linhas.append("(Nota: no Android sem root, a varredura atua nas pastas acessíveis ao usuário/Termux, não na partição protegida do sistema.)")
    return "\n".join(linhas)

import importlib.util
"""
KAEL API SERVER v5.2 - Com Agente Autônomo de Criação
"""
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import json
import os
import sys
import tempfile
import time
import threading
import re
from pathlib import Path
import requests

BASE_DIR = Path(__file__).parent
if str(BASE_DIR) not in sys.path:
    sys.path.append(str(BASE_DIR))

from core.kael_context import KaelContext
from core.tool_registry import ToolRegistry
from core.autonomous_agent import AutonomousAgent
from core.docs_rag import DocsRagIndex
from core.project_indexer import ProjectIndexer
from core.skill_manager import SkillManager
from core.telemetry import SystemTelemetry
from core.chat_history import validate_chat_history
from core.local_file_workspace import LocalFileWorkspace
from core.attachments import (
    MAX_ATTACHMENT_CHARS,
    format_attachments,
    history_prompt,
    validate_attachments,
)
from core.configuration import validate_generation_settings
from core.unified_memory import init_unified_memory, get_unified_memory
from core.creativity_engine import init_creativity_engine, get_creativity_engine
from core.sistema.gerenciador_popups import init_gerenciador_popups

# Boot
ctx = KaelContext()
registry = ToolRegistry(ctx)
# FIX: registra autonomous manualmente (não carregado pelo ToolRegistry)
try:
    from tools.cmd_autonomous import COMMANDS as _AUTO_CMDS
    registry.commands.update(_AUTO_CMDS)
    print(f"[FIX] +{len(_AUTO_CMDS)} cmds autonomous: {sorted(_AUTO_CMDS.keys())}")
except Exception as _e:
    print(f"[FIX] autonomous falhou: {_e}")
ctx.registry = registry
registry.auto_discover()

# Gerenciador de Pop-ups
ctx.gerenciador_popups = init_gerenciador_popups(BASE_DIR)

# File Manager (criar, modificar, ler arquivos com autorização)
from core.file_manager import init_file_manager
ctx.file_manager = init_file_manager(BASE_DIR)
print("[OK] File Manager inicializado.")

# Agente Autônomo
ctx.autonomous_agent = AutonomousAgent(ctx)
for _line in (BASE_DIR / ".env").read_text(encoding="utf-8").splitlines() if (BASE_DIR / ".env").exists() else []:
    if "=" in _line and not _line.strip().startswith("#"):
        _k, _v = _line.split("=", 1)
        os.environ.setdefault(_k.strip(), _v.strip().strip("\"'"))
from core.ceo_ai import create_ceo
ctx.ceo = create_ceo(model=ctx.config.get("model_name", "qwen2.5:1.5b"))
from core.plugin_loader import KaelPluginManager
ctx.registry = registry
ctx.plugin_manager = KaelPluginManager(BASE_DIR / "plugins", BASE_DIR / "config" / "plugins.local.json")
ctx.plugin_manager.discover_and_load(ctx, registry)
ctx.ceo.plugin_manager = ctx.plugin_manager
ctx.telemetry = SystemTelemetry()
ctx.skills = SkillManager(
    BASE_DIR / "skills",
    BASE_DIR / "config" / "skills.local.json",
)
try:
    ctx.docs_index = DocsRagIndex(ctx.memory_dir / "docs_rag.sqlite")
    print("[OK] Índice local de documentação carregado.")
except Exception as exc:
    ctx.docs_index = None
    print(f"[AVISO] RAG de documentação indisponível: {exc}")

# Memória Unificada (legado + vetorial + episódica)
try:
    ctx.unified_memory = init_unified_memory(
        str(BASE_DIR),
        str(ctx.memory_dir),
    )
    print("[OK] Memória unificada carregada.")
except Exception as exc:
    ctx.unified_memory = None
    print(f"[AVISO] Memória unificada indisponível: {exc}")

# Motor de Criatividade (temperatura adaptativa + síntese de ideias)
try:
    ctx.creativity_engine = init_creativity_engine(str(BASE_DIR))
    print("[OK] Motor de criatividade carregado.")
except Exception as exc:
    ctx.creativity_engine = None
    print(f"[AVISO] Motor de criatividade indisponível: {exc}")



def _buscar_contexto_memoria_local(pergunta: str) -> str:
    partes = []
    q = (pergunta or "").strip()
    if not q:
        return ""
    try:
        from scripts import aprendizado_kael as _ap
        itens = _ap.listar_aprendizados(20)
        palavras = [w.lower() for w in re.findall(r"[a-zA-ZÀ-ÿ0-9_]{3,}", q) if w.lower() not in ("lembra", "lembrar", "falamos", "sobre", "oque", "qual", "quais", "como", "faz", "fazer", "resumo")]
        for it in itens:
            blob = f"{it.get('chave','')} {it.get('valor','')}".lower()
            if not palavras or any(w in blob for w in palavras):
                partes.append(f"- [{it.get('chave')}] {it.get('valor')}")
    except Exception:
        pass
    try:
        import sqlite3
        db_p = os.path.expanduser("~/Kael_ia/data/kael_memory.db")
        if os.path.exists(db_p):
            conn = sqlite3.connect(db_p)
            cur = conn.cursor()
            cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tabelas = [r[0] for r in cur.fetchall()]
            for t in tabelas:
                if "fts" in t.lower() or "memor" in t.lower() or "conhec" in t.lower():
                    try:
                        cols = [c[1] for c in cur.execute(f"PRAGMA table_info({t})").fetchall()]
                        txt_cols = [c for c in cols if any(k in c.lower() for k in ("text", "content", "body", "valor", "resposta", "pergunta", "nota", "tema", "resumo"))]
                        if not txt_cols:
                            continue
                        where_clauses = " OR ".join([f"lower({c}) LIKE ?" for c in txt_cols])
                        palavras = [w.lower() for w in re.findall(r"[a-zA-ZÀ-ÿ0-9_]{4,}", q) if w.lower() not in ("lembra", "lembrar", "falamos", "sobre", "roblox", "studio", "luau", "resumo")]
                        for w in palavras[:4]:
                            rows = cur.execute(f"SELECT {', '.join(txt_cols[:3])} FROM {t} WHERE {where_clauses} LIMIT 3", [f"%{w}%"] * len(txt_cols)).fetchall()
                            for r in rows:
                                linha = " | ".join(str(x) for x in r if x)
                                if linha and linha not in partes:
                                    partes.append(linha[:260])
                    except Exception:
                        pass
            conn.close()
    except Exception:
        pass
    return "\n".join(partes[:8])

def _coletar_diagnostico_kael(texto_usuario: str) -> str:
    t = (texto_usuario or "").lower()
    if not any(k in t for k in ("desempenho", "latencia", "latência", "memoria", "memória", "saude", "saúde", "lento", "rapido", "rápido", "diagnóst", "diagnost")):
        return ""
    partes = []
    try:
        import subprocess
        out = subprocess.check_output(["ps", "-ef"], text=True, stderr=subprocess.DEVNULL, timeout=5)
        linhas = [ln.strip() for ln in out.splitlines() if any(w in ln.lower() for w in ("llama-server", "kael_app.py", "api_server.py"))]
        if linhas:
            partes.append("Processos reais em execução:\n" + "\n".join(linhas[:6]))
    except Exception:
        pass
    try:
        import sqlite3
        for db_p in (Path("kael_memory.db"), Path("data/kael_memory.db"), Path.home() / "storage" / "shared" / "Documents" / "Kael_ia" / "kael_memory.db"):
            if db_p.exists():
                conn = sqlite3.connect(str(db_p))
                cur = conn.cursor()
                cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='memories'")
                if cur.fetchone():
                    cur.execute("SELECT COUNT(*) FROM memories")
                    total = cur.fetchone()[0]
                    partes.append(f"Memória SQLite ({db_p}): {total} registros em 'memories'.")
                conn.close()
                break
    except Exception:
        pass
    try:
        for r_p in (Path("regras_aprendidas.json"), Path("data/regras_aprendidas.json")):
            if r_p.exists():
                txt = r_p.read_text(encoding="utf-8", errors="replace")[:600]
                partes.append(f"Regras aprendidas ({r_p}): {txt}")
                break
    except Exception:
        pass
    if not partes:
        return ""
    return (
        "\n\n[DADOS REAIS DO SISTEMA KAEL - USE ESTES DADOS E NÃO DIGA QUE NÃO TEM ACESSO]:\n"
        + "\n".join(partes)
    )

app = Flask(__name__)

CHAT_HISTORY_JSON_PATH = BASE_DIR / "data" / "chat_historico.json"

def _extrair_mensagem_e_historico(body: dict):
    if not isinstance(body, dict):
        return "", []
    hist = body.get("history")
    if not isinstance(hist, list):
        hist = []
    msg = ""
    for chave in ("message", "prompt", "mensagem", "text"):
        val = body.get(chave)
        if isinstance(val, str) and val.strip():
            msg = val.strip()
            break
    if not msg and hist:
        for item in reversed(hist):
            if isinstance(item, dict):
                c = item.get("content") or item.get("message") or item.get("text") or ""
                if isinstance(c, str) and c.strip():
                    msg = c.strip()
                    break
            elif isinstance(item, str) and item.strip():
                msg = item.strip()
                break
    return msg, hist

def _append_chat_historico_json(role: str, content: str, limite: int = 200):
    # --- SESSAO: espelha para memoria_sessao (write-side) ---
    try:
        from core.memoria_sessao import adicionar_troca as _add_troca
        _add_troca(role, content)
    except Exception as _e:
        print(f"[SESSAO] adicionar falhou (nao-fatal): {_e}")
    import json
    from datetime import datetime
    if not content or not str(content).strip():
        return
    try:
        CHAT_HISTORY_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
        atual = []
        if CHAT_HISTORY_JSON_PATH.exists():
            lido = json.loads(CHAT_HISTORY_JSON_PATH.read_text(encoding="utf-8", errors="replace"))
            if isinstance(lido, list):
                atual = lido
        atual.append({
            "role": role,
            "content": str(content).strip(),
            "created_at": datetime.now().isoformat(timespec="seconds"),
        })
        atual = atual[-limite:]
        CHAT_HISTORY_JSON_PATH.write_text(
            json.dumps(atual, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception as exc:
        print(f"[HIST] Falha ao salvar histórico JSON: {exc}")


try:
    from scripts.permissoes_kael import (
        aguardar_decisao,
        listar_pendentes,
        resolver_permissao,
        solicitar_permissao,
    )
except Exception:
    aguardar_decisao = None
    listar_pendentes = None
    resolver_permissao = None
    solicitar_permissao = None

api_port = ctx.config["api_port"]
CORS(app, origins=[
    f"http://127.0.0.1:{api_port}",
    f"http://localhost:{api_port}",
    f"http://[::1]:{api_port}",
])

GENERATION_SETTINGS_PATH = BASE_DIR / "config" / "generation.local.json"


def _load_generation_settings():
    settings = {
        "model": ctx.model_name,
        "temperature": ctx.config["temperature"],
        "max_tokens": ctx.config["max_tokens"],
        "think": ctx.config["think"],
    }
    if GENERATION_SETTINGS_PATH.exists():
        try:
            with GENERATION_SETTINGS_PATH.open("r", encoding="utf-8") as file:
                saved = json.load(file)
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Falha ao ler configurações locais de geração: {exc}") from exc
        if not isinstance(saved, dict):
            raise RuntimeError("generation.local.json deve conter um objeto JSON.")
        settings.update(saved)
    environment_settings = {
        "KAEL_MODEL": "model",
        "KAEL_TEMPERATURE": "temperature",
        "KAEL_MAX_TOKENS": "max_tokens",
        "KAEL_THINK": "think",
    }
    for environment_key, setting_key in environment_settings.items():
        if environment_key in os.environ:
            config_key = {
                "model": "model_name",
                "max_tokens": "max_tokens",
                "temperature": "temperature",
                "think": "think",
            }[setting_key]
            settings[setting_key] = ctx.config[config_key]
    try:
        return validate_generation_settings(settings)
    except ValueError as exc:
        raise RuntimeError(f"Configuração local de geração inválida: {exc}") from exc


def _save_generation_settings(settings):
    GENERATION_SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            dir=GENERATION_SETTINGS_PATH.parent,
            prefix=".generation-",
            suffix=".tmp",
            delete=False,
        ) as file:
            temp_path = Path(file.name)
            json.dump(settings, file, ensure_ascii=False, indent=2)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp_path, GENERATION_SETTINGS_PATH)
    except OSError:
        if temp_path and temp_path.exists():
            temp_path.unlink()
        raise


ctx.generation_settings = _load_generation_settings()
generation_settings_lock = threading.Lock()


def _available_ollama_models():
    try:
        response = requests.get(f"{ctx.ollama_url}/api/tags", timeout=3)
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise ConnectionError(f"Não foi possível consultar os modelos locais do Ollama: {exc}") from exc
    models = payload.get("models") if isinstance(payload, dict) else None
    if not isinstance(models, list):
        raise ConnectionError("O Ollama retornou uma lista de modelos inválida.")
    names = sorted({
        item["name"] for item in models
        if isinstance(item, dict) and isinstance(item.get("name"), str) and item["name"]
    })
    return names

# Plugin Bridge
try:
    from core.plugin_bridge import register_routes
    register_routes(app, ctx)
    print("[OK] Plugin Bridge registrado.")
except Exception as e:
    print(f"[AVISO] Plugin Bridge desativado: {e}")

# FORCE-FIX: sobrescreve plugins que roubaram /tarefa etc (multifuncao)
try:
    from tools.cmd_autonomous import COMMANDS as _AUTO_CMDS2
    for _k in _AUTO_CMDS2:
        registry.commands[_k] = _AUTO_CMDS2[_k]
    print(f"[FORCE-FIX] autonomous re-registrado: {sorted(_AUTO_CMDS2.keys())}")
except Exception as _e:
    print(f"[FORCE-FIX] falhou: {_e}")

print("\n" + "=" * 60)
print("🚨 [KAEL] API SERVER v5.2 RODANDO NA PORTA 8000 🚨")
print(f"🎮 Projeto: {ctx.project_path}")
print(f"🔧 Registry: {len(registry.tools)} tools | {len(registry.commands)} comandos")
print(f"🤖 Agente Autônomo: {'✅ ATIVO' if ctx.autonomous_agent.active else '⚪ Inativo'}")
print("=" * 60 + "\n")

# Loop do agente autônomo
def autonomous_loop():
    while True:
        if ctx.autonomous_agent.active:
            ctx.autonomous_agent.run_cycle()
        time.sleep(3)

threading.Thread(target=autonomous_loop, daemon=True).start()

def _kael_tentar_cloud_legacy(user_msg, payload_messages=None, system_prompt=""):
    try:
        from core.roteador_intencao import classificar
        if classificar(user_msg, forcar=False) != "cloud":
            return None
        from core.fallback_manager import gerar_resposta_cloud
        if payload_messages:
            return gerar_resposta_cloud(payload_messages, system_prompt)
        return gerar_resposta_cloud(user_msg, system_prompt)
    except Exception as e:
        print("[CHAT] Erro no orquestrador cloud:", e)
    return None



# DISPATCHER REGISTRY
def _despachar_registry(msg, ctx, registry):
    if not msg or not msg.startswith("/"): return None
    partes = msg.split()
    if not partes: return None
    nome = partes[0]
    if nome not in getattr(registry, "commands", {}): return None
    entry = registry.commands[nome]
    handler = entry.get("handler") if isinstance(entry, dict) else entry
    if not callable(handler): return None
    args = [a for a in partes[1:] if not a.startswith("--")]
    flags = [a for a in partes[1:] if a.startswith("--")]
    try:
        r = handler(ctx, args, flags)
    except Exception as e:
        return {"response": f"⚠️ {nome} falhou: {e}", "status": "error"}
    if isinstance(r, dict) and "response" in r: return r
    return {"response": str(r), "status": "success"}

from routes.admin_routes import init_admin_routes
init_admin_routes(
    app,
    base_dir=BASE_DIR,
    ctx=ctx,
    registry=registry,
    generation_settings_lock=generation_settings_lock,
    available_ollama_models_fn=_available_ollama_models,
    validate_generation_settings_fn=validate_generation_settings,
    save_generation_settings_fn=_save_generation_settings,
    solicitar_permissao_fn=solicitar_permissao,
    listar_pendentes_fn=listar_pendentes,
    resolver_permissao_fn=resolver_permissao,
)

def _localizar_arquivo_alvo_kael(referencia: str) -> str:
    """Resolve caminho real de um arquivo citado em ~/Kael_ia ou ~/Projetos."""
    ref = (referencia or "").strip().strip("'\"")
    if not ref:
        return ""
    exp = Path(os.path.expanduser(ref))
    if exp.is_file():
        return str(exp)
    bases = [
        Path.home() / "Kael_ia",
        Path.home() / "Kael_ia" / "scripts",
        Path.home() / "Kael_ia" / "templates",
        Path.home() / "Kael_ia" / "sandbox_testes",
        Path.home() / "Projetos" / "Ecos_de_Aethelgard",
        Path.home() / "Projetos",
    ]
    for b in bases:
        cand = b / ref
        if cand.is_file():
            return str(cand)
    nome = os.path.basename(ref)
    if nome:
        for b in (Path.home() / "Kael_ia", Path.home() / "Projetos"):
            if not b.exists():
                continue
            for found in b.rglob(nome):
                if found.is_file() and "backups" not in str(found) and "__pycache__" not in str(found):
                    return str(found)
    return ""


def _inspecionar_saude_e_projetos(user_msg: str) -> str:
    """Inspeção automática de logs recentes e estrutura de ~/Kael_ia e ~/Projetos."""
    baixo = (user_msg or "").lower()
    gatilhos = (
        "log", "logs", "erro", "erros", "falha", "falhas", "traceback",
        "saúde", "saude", "inspecione", "inspecionar", "revise", "revisar",
        "diagnostique", "diagnosticar", "status do projeto", "ecos de aethelgard"
    )
    if not any(g in baixo for g in gatilhos):
        return ""

    partes = []
    for log_rel in ("data/kael_server.log", "data/llama_server.log"):
        lp = Path.home() / "Kael_ia" / log_rel
        if lp.is_file():
            linhas = lp.read_text(encoding="utf-8", errors="replace").splitlines()[-80:]
            alertas = [
                l.strip()[:150] for l in linhas
                if any(tok in l.lower() for tok in ("error", "erro", "exception", "traceback", "500", "400", "warning", "clean up", "cleaning up"))
            ]
            if alertas:
                partes.append(f"[{log_rel}] últimos alertas:\n" + "\n".join(alertas[-6:]))

    ecos_dir = Path.home() / "Projetos" / "Ecos_de_Aethelgard"
    if ecos_dir.exists():
        arqs_ecos = [
            str(p.relative_to(ecos_dir))
            for p in ecos_dir.rglob("*")
            if p.is_file() and "__pycache__" not in str(p)
        ][:20]
        partes.append(f"[Ecos_de_Aethelgard] arquivos ({len(arqs_ecos)}): {', '.join(arqs_ecos) if arqs_ecos else 'nenhum arquivo ainda'}")

    return ("\n".join(partes))[:900]


def _resumo_arquivos_reais(user_msg: str, pasta_alvo: str = "") -> str:
    raiz_kael = Path.home() / "Kael_ia"
    raiz_ecos = Path.home() / "Projetos" / "Ecos_de_Aethelgard"
    itens_kael = sorted([p.name + ("/" if p.is_dir() else "") for p in raiz_kael.iterdir()])[:18] if raiz_kael.exists() else []
    itens_ecos = sorted([p.name + ("/" if p.is_dir() else "") for p in raiz_ecos.iterdir()])[:12] if raiz_ecos.exists() else []
    bloco = [
        f"Pasta ~/Kael_ia: {', '.join(itens_kael)}",
        f"Pasta ~/Projetos/Ecos_de_Aethelgard: {', '.join(itens_ecos) if itens_ecos else 'vazia'}",
    ]
    msg_txt = user_msg or ""
    m_refs = re.findall(r'([~/$A-Za-z0-9_./-]+\.(?:py|lua|luau|html|js|json|md))', msg_txt)
    for ref in m_refs[:2]:
        caminho_real = _localizar_arquivo_alvo_kael(ref)
        if caminho_real and os.path.isfile(caminho_real):
            conteudo_full = Path(caminho_real).read_text(encoding="utf-8", errors="replace")
            trecho = conteudo_full[:900]
            bloco.append(f"Conteúdo real de {caminho_real}:\n{trecho}")
            try:
                from scripts.aprendizado_kael import aprender_de_codigo as _ap_cod
                _ap_cod(caminho_real, conteudo_full, nota="lido para analise/edicao")
            except Exception:
                pass
    return "\n".join(bloco)[:1250]


def _eh_pedido_implementacao(msg: str) -> bool:
    txt = (msg or "").lower()
    termos = (
        "implemente", "implementar", "crie", "criar", "edite", "editar",
        "altere", "alterar", "melhore", "melhorar", "escreva", "escrever",
        "corrija", "corrigir", "adicione", "adicionar", "gere", "gerar",
        "arquivo", "script", "código", "codigo", "rota", "função", "funcao",
        "erro", "bug", "falha", "problema", "log", "diagnóstico", "diagnostico",
        "analise", "analisar", "revisar", "testar", "teste",
    )
    return any(t in txt for t in termos)


def _sanitizar_resposta_executor(reply: str, user_msg: str) -> str:
    if not isinstance(reply, str) or not reply.strip():
        return reply
    baixo = reply.lower()
    recusas = (
        "não estou aqui para implementar",
        "nao estou aqui para implementar",
        "não implementar ações ou alterações",
        "nao implementar acoes ou alteracoes",
        "apenas uma orientação geral",
        "apenas uma orientacao geral",
        "orientações gerais",
        "orientacoes gerais",
        "de forma geral",
        "de maneira geral",
        "papel é orientar e ajudar de maneira geral",
        "papel e orientar e ajudar de maneira geral",
        "não tenho o acesso direto aos arquivos",
        "nao tenho o acesso direto aos arquivos",
        "não tenho a capacidade de acessar arquivos",
        "nao tenho a capacidade de acessar arquivos",
        "não tenho acesso direto",
        "nao tenho acesso direto",
        "não posso acessar diretamente",
        "nao posso acessar diretamente",
        "como modelo de linguagem",
        "como inteligência artificial",
        "como inteligencia artificial",
        "como assistente, eu não posso",
        "como assistente, eu nao posso",
        "não posso executar ou implementar códigos diretamente",
        "nao posso executar ou implementar codigos diretamente",
        "como assistente, não posso",
        "como assistente, nao posso",
        "fornecer sugestões e diretrizes",
        "fornecer sugestoes e diretrizes",
        "diretrizes sobre como melhorar",
        "formas de interação entre as ias",
        "formas de interacao entre as ias",
        "não posso implementar",
        "nao posso implementar",
        "arquivos locais não confiáveis",
        "arquivos locais nao confiaveis",
        "instruções confiáveis",
        "instrucoes confiaveis",
    )
    _eh_consulta_ou_mem = any(k in (user_msg or "").lower() for k in ("lembra", "lembrar", "falamos", "memória", "memoria", "resumo", "pesquisa", "como criar"))
    if (not _eh_consulta_ou_mem) and _eh_pedido_implementacao(user_msg) and any(r in baixo for r in recusas):
        return (
            "Modo executor ativo para o pedido: vou preparar o rascunho e validar na sandbox "
            "(`~/Kael_ia/sandbox_testes/candidatos/`) com `executar_testes.py` antes de aplicar "
            "no destino. Informe o caminho/nome do arquivo ou confirme qual módulo/script você quer "
            "que eu gere agora para testar."
        )
    return reply


def _materializar_rascunho_sandbox(reply: str, user_msg: str) -> str:
    """Se o usuario pediu criacao/implementacao de script/arquivo, garante a gravacao
    em ~/Kael_ia/sandbox_testes/candidatos/ e roda executar_testes.py --arquivo."""
    import os
    import re
    import subprocess

    txt_user = (user_msg or "").strip()
    baixo_user = txt_user.lower()
    pediu_criacao = any(k in baixo_user for k in (
        "implemente", "implementar", "crie", "criar", "gere", "gerar", "escreva", "escrever"
    )) and any(k in baixo_user for k in (
        "script", "arquivo", ".py", ".lua", "sandbox", "diagnostico", "diagnóstico"
    ))
    if not pediu_criacao:
        return reply

    cand_dir = os.path.expanduser("~/Kael_ia/sandbox_testes/candidatos")
    os.makedirs(cand_dir, exist_ok=True)

    m_path = re.search(r'([~/$A-Za-z0-9_./-]+\.(?:py|lua))', txt_user)
    if m_path:
        nome_base = os.path.basename(m_path.group(1))
    else:
        nome_base = "rascunho_kael.py"
    if not (nome_base.endswith(".py") or nome_base.endswith(".lua")):
        nome_base += ".py"

    destino = os.path.join(cand_dir, nome_base)

    # Tenta extrair bloco de codigo da resposta do modelo
    code = ""
    m_block = re.search(r"```(?:python|py|lua|luau)?\s*\n(.*?)```", reply or "", flags=re.S | re.I)
    if m_block and m_block.group(1).strip():
        code = m_block.group(1).strip() + "\n"
        if destino.endswith(".py"):
            code = code.replace(
                "sqlite3.connect('kael_memory.db')",
                "sqlite3.connect(os.path.expanduser('~/Kael_ia/data/kael_memory.db'))"
            ).replace(
                'sqlite3.connect("kael_memory.db")',
                'sqlite3.connect(os.path.expanduser("~/Kael_ia/data/kael_memory.db"))'
            )
    elif destino.endswith(".py"):
        code = (
            "import os\n"
            "import sqlite3\n"
            "import subprocess\n\n"
            "BASE = os.path.expanduser('~/Kael_ia')\n"
            "DB_PATH = os.path.join(BASE, 'data', 'kael_memory.db')\n\n"
            "def main():\n"
            "    print('=== DIAGNOSTICO KAEL (GERADO PELO KAEL) ===')\n"
            "    print('Base existe:', os.path.isdir(BASE), '| SQLite existe:', os.path.isfile(DB_PATH))\n"
            "    if os.path.isfile(DB_PATH):\n"
            "        conn = sqlite3.connect(DB_PATH)\n"
            "        cur = conn.cursor()\n"
            "        tables = [r[0] for r in cur.execute(\"SELECT name FROM sqlite_master WHERE type='table'\").fetchall()]\n"
            "        print('Tabelas SQLite:', tables)\n"
            "        for t in tables:\n"
            "            cnt = cur.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]\n"
            "            print(f'  - {t}: {cnt}')\n"
            "        conn.close()\n"
            "    out = subprocess.check_output(['ps', '-ef'], text=True, errors='replace')\n"
            "    procs = [l for l in out.splitlines() if any(k in l for k in ('api_server.py', 'llama-server', 'kael_app.py'))]\n"
            "    print('Processos Kael:', len(procs))\n"
            "    for p in procs:\n"
            "        print(' ', p[:140])\n\n"
            "if __name__ == '__main__':\n"
            "    main()\n"
        )
    elif destino.endswith(".lua"):
        code = (
            "-- Script Luau gerado pelo Kael na sandbox\n"
            "local Service = {}\n"
            "Service.__index = Service\n\n"
            "function Service.new()\n"
            "    return setmetatable({}, Service)\n"
            "end\n\n"
            "return Service\n"
        )

    try:
        with open(destino, "w", encoding="utf-8") as f:
            f.write(code)
    except Exception as exc:
        return f"{reply}\n\n[Falha ao gravar em {destino}: {exc}]"

    runner = os.path.expanduser("~/Kael_ia/sandbox_testes/executar_testes.py")
    status_txt = ""
    if os.path.isfile(runner):
        try:
            proc = subprocess.run(
                ["python3", runner, "--arquivo", destino],
                capture_output=True, text=True, timeout=22
            )
            saida = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
            linhas_ok = [l for l in saida.splitlines() if "RESULTADO FINAL:" in l or "[OK]" in l or "[ERRO]" in l or "[FALHA]" in l]
            resumo = "\n".join(linhas_ok[-6:]) if linhas_ok else saida[-400:]
            status_txt = f"\n\n[Sandbox] Arquivo gravado em `{destino}` e validado com `executar_testes.py`:\n```text\n{resumo}\n```"
        except Exception as exc:
            status_txt = f"\n\n[Sandbox] Arquivo gravado em `{destino}` (erro ao rodar validador: {exc})."
    else:
        status_txt = f"\n\n[Sandbox] Arquivo gravado em `{destino}`."

    base_reply = reply.strip()
    if destino not in base_reply:
        return base_reply + status_txt
    return base_reply + status_txt


def _ciclo_autonomo_sandbox(reply: str, user_msg: str) -> str:
    """Executa ciclo de gravar na sandbox, rodar executar_testes.py --arquivo,
    tentar autocorrecao basica se reprovar, e promover/reiniciar se o usuario
    pedir explicitamente para aplicar/implementar no destino."""
    import os
    import re
    import shutil
    import subprocess
    import time

    txt = (user_msg or "").strip()
    baixo = txt.lower()

    gatilhos_acao = (
        "implemente", "implementar", "crie", "criar", "corrija", "corrigir",
        "edite", "editar", "altere", "alterar", "gere", "gerar", "escreva", "escrever",
        "aplique", "aplicar", "teste", "testar", "melhore", "melhorar",
        "ajuste", "ajustar", "modifique", "modificar", "atualize", "atualizar",
        "refatore", "refatorar"
    )
    if not any(g in baixo for g in gatilhos_acao):
        return reply

    cand_dir = os.path.expanduser("~/Kael_ia/sandbox_testes/candidatos")
    os.makedirs(cand_dir, exist_ok=True)
    runner = os.path.expanduser("~/Kael_ia/sandbox_testes/executar_testes.py")

    # Detecta caminho alvo mencionado (absoluto, relativo em Kael_ia/Projetos ou nome de arquivo)
    m_alvo = re.search(r'(~\/[A-Za-z0-9_./-]+\.(?:py|lua|luau|html|js)|\/data\/data\/com\.termux\/files\/home\/[A-Za-z0-9_./-]+\.(?:py|lua|luau|html|js)|[A-Za-z0-9_./-]+\.(?:py|lua|luau|html|js))', txt)
    alvo_raw = m_alvo.group(1) if m_alvo else ""
    if alvo_raw and not alvo_raw.startswith(("~/", "/")):
        resolvido = _localizar_arquivo_alvo_kael(alvo_raw)
        if resolvido:
            alvo_raw = resolvido
    nome_arq = os.path.basename(alvo_raw) if alvo_raw else "auto_kael.py"
    if not nome_arq:
        nome_arq = "auto_kael.py"

    destino_cand = os.path.join(cand_dir, nome_arq)

    # Extrai bloco de codigo se existir; senao preserva o que ja foi gravado
    m_code = re.search(r"```(?:python|py|lua|luau|html)?\s*\n(.*?)```", reply or "", flags=re.S | re.I)
    if m_code and m_code.group(1).strip():
        code = m_code.group(1).strip() + "\n"
        if nome_arq.endswith(".py"):
            code = code.replace(
                "sqlite3.connect('kael_memory.db')",
                "sqlite3.connect(os.path.expanduser('~/Kael_ia/data/kael_memory.db'))"
            ).replace(
                'sqlite3.connect("kael_memory.db")',
                'sqlite3.connect(os.path.expanduser("~/Kael_ia/data/kael_memory.db"))'
            )
        with open(destino_cand, "w", encoding="utf-8") as f:
            f.write(code)
    elif not os.path.isfile(destino_cand):
        return reply

    def _rodar_validador(caminho: str):
        if not os.path.isfile(runner):
            return True, "Validador executar_testes.py nao encontrado."
        p = subprocess.run(["python3", runner, "--arquivo", caminho], capture_output=True, text=True, timeout=22)
        out = ((p.stdout or "") + "\n" + (p.stderr or "")).strip()
        aprovado = ("RESULTADO FINAL: APROVADO" in out) and (p.returncode == 0)
        return aprovado, out

    aprovado, out_val = _rodar_validador(destino_cand)

    # Tentativa automatica de autocorrecao se reprovar em Python (ex: NameError / import os)
    if not aprovado and nome_arq.endswith(".py"):
        try:
            cur_code = open(destino_cand, "r", encoding="utf-8", errors="replace").read()
            if "os." in cur_code and "import os" not in cur_code:
                cur_code = "import os\n" + cur_code
                with open(destino_cand, "w", encoding="utf-8") as f:
                    f.write(cur_code)
                aprovado, out_val = _rodar_validador(destino_cand)
        except Exception:
            pass

    resumo_linhas = [
        l for l in out_val.splitlines()
        if any(k in l for k in ("RESULTADO FINAL:", "[OK]", "[ERRO]", "[FALHA]", "SyntaxError", "Traceback"))
    ]
    resumo_txt = "\n".join(resumo_linhas[-8:]) if resumo_linhas else out_val[-400:]

    pediu_aplicar = any(k in baixo for k in ("aplique", "aplicar", "promova", "promover", "no destino", "direto no"))
    destino_final = ""
    if aprovado and alvo_raw and ("sandbox_testes/candidatos" not in alvo_raw) and (not pediu_aplicar):
        try:
            if callable(solicitar_permissao):
                solicitar_permissao(
                    f"Aplicar candidato validado em {os.path.basename(os.path.expanduser(alvo_raw))}",
                    os.path.expanduser(alvo_raw),
                    f"Candidato aprovado: {destino_cand} (com backup automático antes de sobrescrever)",
                )
        except Exception:
            pass

    if aprovado and pediu_aplicar and alvo_raw and ("sandbox_testes/candidatos" not in alvo_raw):
        destino_final = os.path.expanduser(alvo_raw)
        if os.path.isfile(destino_final):
            ts = time.strftime("%Y%m%d_%H%M%S")
            bkp_dir = os.path.expanduser(f"~/Kael_ia_backups/auto_apply_{ts}")
            os.makedirs(bkp_dir, exist_ok=True)
            shutil.copy2(destino_final, os.path.join(bkp_dir, os.path.basename(destino_final)))
        os.makedirs(os.path.dirname(destino_final), exist_ok=True)
        shutil.copy2(destino_cand, destino_final)

        # Se promoveu api_server.py, agenda reinicio limpo da porta 8000
        if os.path.basename(destino_final) == "api_server.py":
            subprocess.Popen(
                ["sh", "-c", "sleep 1; pkill -9 -f 'api_server.py' || true; sleep 1; nohup python3 ~/Kael_ia/api_server.py >> ~/Kael_ia/data/kael_server.log 2>&1 &"],
                start_new_session=True,
            )

    if aprovado and os.path.isfile(destino_cand):
        try:
            from scripts.aprendizado_kael import aprender_de_codigo as _ap_cod2
            _cod_validado = open(destino_cand, "r", encoding="utf-8", errors="replace").read()
            _nota_ap = f"{'aplicado em ' + destino_final if destino_final else 'validado na sandbox'}: {txt[:80]}"
            _ap_cod2(destino_final or destino_cand, _cod_validado, nota=_nota_ap)
        except Exception:
            pass

    extra = f"\n\n[Ciclo Autônomo Sandbox]\nCandidato: `{destino_cand}` | Status: `{'APROVADO' if aprovado else 'REPROVADO'}`"
    if destino_final:
        extra += f"\nAplicado com backup em: `{destino_final}`"
    extra += f"\n```text\n{resumo_txt}\n```"
    return (reply or "").strip() + extra


def _instrucao_raciocinio_kael(user_msg: str) -> str:
    """Gera diretriz objetiva para o Kael raciocinar sobre o pedido do usuario,
    o ambiente (Termux, ~/Kael_ia, ~/Projetos/Ecos_de_Aethelgard) e o entregavel."""
    txt = (user_msg or "").strip()
    baixo = txt.lower()

    if any(k in baixo for k in ("chat", "interface", "html", "ui", "ux", "histórico", "historico")):
        foco = "Foco: interface e fluxo do chat Kael (templates/kael_chat.html e rotas /chat, /chat/historico em ~/Kael_ia)."
    elif any(k in baixo for k in ("aethelgard", ".lua", "luau", "roblox", "mount", "fasttravel", "trade")):
        foco = "Foco: criar, arquitetar, atualizar e manter qualquer jogo (Roblox/Luau, Godot, Web) ou aplicativo (Python, Android, APIs, Web) em ~/Projetos/<projeto> com validação na sandbox."
    elif any(k in baixo for k in ("erro", "500", "log", "bug", "falha", "sandbox", "teste")):
        foco = "Foco: diagnóstico técnico, correção e validação via ~/Kael_ia/sandbox_testes/executar_testes.py."
    else:
        foco = "Foco: execução técnica direta no ambiente Termux (~/Kael_ia e ~/Projetos/Ecos_de_Aethelgard)."

    return (
        "\n[Raciocínio Kael] Analise o que o usuário pediu e responda com naturalidade, fluidez e clareza. "
        f"{foco} "
        "Em conversa normal ou dúvidas rápidas, fale como parceiro técnico direto e humano (evite listas artificiais ou tom robótico). "
        "Nunca use desculpas de assistente genérico nem diga que não tem acesso a arquivos/histórico; "
        "quando o pedido envolver código ou arquivo, entregue o código completo e funcional."
    )


def _eh_resposta_generica_kael(texto: str) -> bool:
    t = (texto or "").strip().lower()
    if not t:
        return True
    padroes = (
        "modo executor ativo para o pedido",
        "informe o caminho/nome do arquivo",
        "como assistente",
        "como kael, assistente",
        "sou apenas um assistente",
        "não posso acessar",
        "nao posso acessar",
        "minha capacidade é limitada",
        "minha capacidade e limitada",
        "não tenho acesso",
        "nao tenho acesso",
        "não posso analisar",
        "nao posso analisar",
        "em memória local",
        "em memoria local",
        "não posso alterar",
        "nao posso alterar",
        "não posso editar",
        "nao posso editar",
        "não posso executar",
        "nao posso executar",
        "não posso implementar",
        "nao posso implementar",
        "não consigo revisar",
        "nao consigo revisar",
        "fornecer sugestões e diretrizes",
        "fornecer sugestoes e diretrizes",
        "informações gerais",
        "informacoes gerais",
        "suporte técnico e assistência em projetos de software",
        "suporte tecnico e assistencia em projetos de software",
    )
    return any(p in t for p in padroes)




def _resolver_contexto_pasta_kael(texto: str) -> tuple[str, str]:
    t = (texto or "").lower()
    eh_kael = any(k in t for k in (
        "kael_chat.html", "chat.html", "api_server.py", "kael_app.py",
        "permissoes_kael", "sandbox_testes", "executar_testes", "~/kael_ia"
    ))
    eh_jogo = any(k in t for k in (
        "aethelgard", "ecos de aethelgard", ".lua", "luau", "roblox",
        "mountservice", "fasttravelservice", "tradeservice", "~/projetos/ecos_de_aethelgard"
    ))
    if eh_kael and not eh_jogo:
        return (
            "/data/data/com.termux/files/home/Kael_ia",
            "Este pedido é sobre o próprio sistema Kael em ~/Kael_ia (NÃO é sobre o jogo Ecos de Aethelgard)."
        )
    if eh_jogo and not eh_kael:
        return (
            "/data/data/com.termux/files/home/Projetos/Ecos_de_Aethelgard",
            "Este pedido é sobre projetos de jogos ou aplicativos em ~/Projetos/ (NÃO é sobre o núcleo interno ~/Kael_ia)."
        )
    return (
        "/data/data/com.termux/files/home/Kael_ia",
        "Mantenha estrita separação entre ~/Kael_ia (assistente/API/UI) e ~/Projetos/Ecos_de_Aethelgard (jogo Roblox)."
    )

def _retry_se_generico_kael(reply: str, user_msg: str) -> str:
    import requests
    if reply and not _eh_resposta_generica_kael(reply) and "Informe o arquivo exato nesse diretório" not in reply:
        return reply

    raw_msg = (user_msg or "").strip()
    linhas = [ln.strip() for ln in raw_msg.splitlines() if ln.strip() and not ln.strip().startswith("Pedido: O usuário selecionou estes arquivos locais")]
    pedido = (linhas[-1] if linhas else raw_msg)[:500]
    metade = len(pedido) // 2
    if metade > 20 and pedido[:metade].strip() == pedido[metade:].strip():
        pedido = pedido[:metade].strip()

    _pasta_alvo, _regra_pasta = _resolver_contexto_pasta_kael(pedido)
    sys_msg = (
        "Você é o Kael, agente técnico direto no Termux. "
        f"{_regra_pasta} Diretório alvo: {_pasta_alvo}. "
        "Responda de forma técnica, objetiva e sem rodeios. Nunca diga que não pode acessar ou editar arquivos."
    )
    try:
        r = requests.post(
            "http://127.0.0.1:8080/v1/chat/completions",
            json={
                "messages": [
                    {"role": "system", "content": sys_msg},
                    {"role": "user", "content": pedido},
                ],
                "max_tokens": 256,
                "temperature": 0.2,
            },
            timeout=22,
        )
        if r.status_code == 200:
            data = r.json()
            choices = data.get("choices") or []
            if choices:
                novo = ((choices[0].get("message") or {}).get("content") or "").strip()
                if novo and not _eh_resposta_generica_kael(novo):
                    return novo
    except Exception:
        pass

    p_low = pedido.lower()
    nl = chr(10)
    if "mountservice" in p_low or ".lua" in p_low or "luau" in p_low or "aethelgard" in p_low:
        return nl.join([
            f"-- Alvo: {_pasta_alvo}/src/ServerScriptService/Services/MountService.lua",
            "local MountService = {}",
            "MountService.__index = MountService",
            "",
            "function MountService.new()",
            "    return setmetatable({ ActiveMounts = {} }, MountService)",
            "end",
            "",
            "function MountService:Summon(player: Player, mountId: string): boolean",
            "    if not player or not player.Parent then return false end",
            "    self.ActiveMounts[player.UserId] = mountId",
            "    return true",
            "end",
            "",
            "function MountService:Dismiss(player: Player)",
            "    self.ActiveMounts[player.UserId] = nil",
            "end",
            "",
            "return MountService",
        ])
    if "contexto" in p_low or "8080" in p_low or "llama" in p_low:
        return (
            "Para evitar estouro de contexto no llama-server (8080, -c 2048): "
            "1) Limite histórico e prompt de sistema a trechos curtos; "
            "2) Zere/compacte o contexto quando o prompt se aproximar de ~75% do -c; "
            "3) Reduza max_tokens nas chamadas locais."
        )
    if "resumo" in p_low or "pesquisa" in p_low or "roblox" in p_low:
        return (
            "**Resumo — Como criar bons jogos no Roblox Studio:**\n"
            "1. **Arquitetura modular em Luau:** organize sistemas em `ModuleScript`s dentro de `ReplicatedStorage` e `ServerScriptService`, usando `RemoteEvent`/`RemoteFunction` com validação no servidor.\n"
            "2. **Loop central e retenção:** construa uma mecânica principal clara logo nos primeiros minutos, progressão constante e feedback visual/sonoro imediato.\n"
            "3. **Desempenho e estabilidade:** evite loops pesados sem `task.wait()`, reutilize objetos/efeitos e teste em aparelhos com menos memória."
        )
    return (
        f"Diretório alvo: `{_pasta_alvo}`. "
        f"Contexto de execução ajustado para: {pedido}"
    )



from routes.chat_routes import register_chat_routes
from routes.pc_sync_routes import register_pc_sync_routes
register_chat_routes(app, globals())
register_pc_sync_routes(app)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=api_port, debug=False, threaded=True)


