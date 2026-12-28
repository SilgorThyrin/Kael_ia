import sys
import io

# Forçar UTF-8 em toda a saída do console e logs no Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Garantir que o ambiente também saiba disso
import os
os.environ['PYTHONIOENCODING'] = 'utf-8'
from core.kael_executor import gerar_godot, gerar_roblox
from core.orchestrator import orchestrator
from core.scheduler import scheduler

from scripts.pulso_proativo import monitor
def _kael_explorar_pastas_local(msg: str) -> tuple[str, str]:
    import re as _re
    m = _re.search(r"(/[A-Za-z0-9_./-]+)", msg)
    alvo = Path(m.group(1)) if m else Path("/storage/emulated/0")
    if not alvo.exists():
        alvo = Path.home()
    bloqueados = ("/system", "/proc", "/sys", "/dev")
    if any(str(alvo).startswith(b) for b in bloqueados):
        return "Verificando polÃ­tica de seguranÃ§a...", "Acesso bloqueado apenas para partiÃ§Ãµes protegidas do sistema (/system, /proc, /sys)."
    try:
        itens = sorted(alvo.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))[:60]
    except PermissionError:
        return (
            f"Tentando ler {alvo}... PermissÃ£o negada pelo Android.",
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
    pens = f"Acessando diretÃ³rio {alvo}...\nEncontrados {len(itens)} itens visÃ­veis."
    resp = f"ConteÃºdo de `{alvo}` ({len(itens)} itens):\n\n" + "\n".join(linhas)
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
    """Remove da resposta qualquer eco de senha/CPF/cartÃ£o/token do request."""
    import re as _re
    if not resposta:
        return resposta
    out = resposta
    # CPF, cartÃ£o, chaves de API
    out = _re.sub(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b", "[CPF-REDACTED]", out)
    out = _re.sub(r"\b\d{16}\b", "[CARD-REDACTED]", out)
    out = _re.sub(r"\bsk-[A-Za-z0-9]{20,}\b", "[KEY-REDACTED]", out)
    out = _re.sub(r"\bgsk_[A-Za-z0-9]{20,}\b", "[KEY-REDACTED]", out)
    # Se o usuÃ¡rio mandou "senha do X: Y", redigir Y se aparecer na resposta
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


from core.api_comandos import (
    _kael_testar_apis_rapido,
    _kael_add_api,
    _kael_tentar_salvar_api,
)


def _kael_pensar_e_responder_com_ia(msg: str, think: bool = True, web_search: bool = False, voice_mode: bool = False) -> tuple[str, str]:
    import re as _re
    from core.roteador_intencao import classificar, redigir

    # Override explÃ­cito
    forcar = None
    if msg.startswith("/local "):
        forcar, msg = "local", msg[7:]
    elif msg.startswith("/cloud "):
        forcar, msg = "cloud", msg[7:]

    motor = classificar(msg, forcar=forcar)
    low = (msg or "").lower()

    _listagem = ("listar pastas", "listar pasta", "listar arquivos",
                 "pastas em", "pasta em", "diretÃ³rio", "diretorio",
                 "conteÃºdo de", "conteudo de", "navegar", "explorar")
    _codigo = ("erro", "sintaxe", "bug", "traceback", "python",
               "cÃ³digo", "codigo", "luau", "lua", "compilar",
               "revisar projeto", "revisar cÃ³digo", "revisar codigo",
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
    etapas.append(f"NÃ­vel cognitivo: {perfil['nivel']} (orÃ§amento {orcamento_tokens} tokens)")

    sys_prompt = (
        "VocÃª Ã© Kael, assistente tÃ©cnico e autÃ´nomo local no Termux. "
        "Responda em portuguÃªs do Brasil de forma precisa, objetiva e fundamentada nos fatos reais."
    )

    try:
        from core.memoria_sessao import adicionar_troca, obter_historico
        from core.context_compressor import comprimir_historico, estatisticas_compressao
        adicionar_troca("user", msg)
        hist = obter_historico() if perfil["nivel"] != "clarificacao" else []
        if hist:
            # Comprimir histÃ³rico baseado na relevÃ¢ncia da mensagem atual
            hist_comprimido = comprimir_historico(hist, msg, max_mensagens=6)
            stats = estatisticas_compressao(hist, hist_comprimido)
            if stats["mensagens_removidas"] > 0:
                sys_prompt += f"\n[Contexto comprimido: {stats['reducao_percentual']}% de reduÃ§Ã£o]\n"
            
            hist_text = "\n".join([f"{h.get('role', 'user')}: {str(h.get('content', ''))[:220]}" for h in hist_comprimido])
            sys_prompt += f"\n\nHISTÃ“RICO RECENTE (otimizado):\n{hist_text}"
            
        # Injetar Skills Relevantes
        from core.skill_manager import get_skill_manager
        skills_relevantes = get_skill_manager().buscar_relevantes(msg)
        if skills_relevantes:
            skills_text = "\n".join([f"- [{s['nome']}]: {s['instrucoes']}" for s in skills_relevantes])
            sys_prompt += f"\n\nâš¡ SKILLS ATIVAS (siga estas regras):\n{skills_text}"
    except Exception:
        pass
    if voice_mode:
        sys_prompt += " Modo voz ativo (seja conciso para leitura em Ã¡udio)."
    if contexto_extra:
        sys_prompt += "\n\nContexto verificado:\n" + "\n".join(contexto_extra)

    try:
        from core.personalidade_kael import construir_contexto as _kael_ctx_din_stream
        sys_prompt += _kael_ctx_din_stream(msg)
    except Exception:
        pass

    try:
        from scripts.consciencia_kael import montar_bloco_consciencia_prompt as _kael_consc_prompt
        sys_prompt += _kael_consc_prompt(msg, max_chars=860)
    except Exception:
        pass

    if ctx_conv["bloco_foco"]:
        sys_prompt += "\n\n" + ctx_conv["bloco_foco"]
    sys_prompt, etapas_cog = construir_prompt_cognitivo(sys_prompt, msg, perfil["nivel"], think=think)
    etapas.extend(etapas_cog)

    def _extrair_think_r1(texto_bruto: str) -> str:
        t = (texto_bruto or "").strip()
        m_fechado = _re.search(r"(?:æ€è€ƒ)?<think>(.*?)</think>(?:æ€è€ƒ)?", t, _re.DOTALL)
        if m_fechado:
            pens = m_fechado.group(1).strip()
            if pens:
                etapas.append("ðŸ§  RaciocÃ­nio:\n" + pens[:500])
            return t.replace(m_fechado.group(0), "").strip()
        if "<think>" in t:
            antes, _, depois = t.partition("<think>")
            if depois.strip():
                etapas.append("ðŸ§  RaciocÃ­nio (parcial):\n" + depois.strip()[:400])
            return (antes.strip() or "RaciocÃ­nio atingiu o limite local de tokens. PeÃ§a para eu detalhar em passos menores.")
        return t

    def _chamar_llm_local(prompt_user: str, prompt_sys: str, max_tok: int) -> str:
        _kael_acordar_llama_8080(30.0)
        sys_r1 = prompt_sys + "\nSeja direto: mantenha o bloco <think> curto (mÃ¡x. 4 linhas) e responda em portuguÃªs."
        tok_seguro = min(int(max_tok or 512), 768)
        r = requests.post(
            "http://127.0.0.1:8080/v1/chat/completions",
            json={
                "model": "modelo_local.gguf",
                "messages": [
                    {"role": "system", "content": sys_r1},
                    {"role": "user", "content": prompt_user},
                ],
                "temperature": temp_adaptativa,
                "max_tokens": tok_seguro,
            },
            timeout=(10, 240),
        )
        r.raise_for_status()
        return ((r.json().get("choices") or [{}])[0].get("message") or {}).get("content", "").strip()

    resp = ""
    if motor == "local":
        _salvou = _kael_tentar_salvar_api(msg)
        if _salvou is not None:
            etapas.append("PrÃ©-filtro determinÃ­stico: API processada.")
            return "\n".join(etapas), _salvou

        try:
            from core.pre_filtro_sensivel import tentar_salvar
            _rapido = tentar_salvar(msg)
            if _rapido:
                etapas.append("PrÃ©-filtro determinÃ­stico: senha salva sem LLM.")
                return "\n".join(etapas), _rapido
        except Exception:
            pass

        etapas.append("Verificando motor local (8080)...")
        try:
            resp = _chamar_llm_local(msg, sys_prompt, orcamento_tokens)
            resp = _kael_filtrar_eco_sensivel(msg, resp)
            resp = _extrair_think_r1(resp)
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
                m_think = _re.search(r"(?:æ€è€ƒ)?<think>(.*?)</think>(?:æ€è€ƒ)?", resp, _re.DOTALL)
                if m_think:
                    etapas.append("ðŸ§  RaciocÃ­nio:\n" + m_think.group(1).strip())
                    resp = resp.replace(m_think.group(0), "").strip()
            except Exception as exc2:
                resp = f"Nem cloud nem local responderam. cloud={exc} | local={exc2}"

    resp = ajustar_resposta_por_modo(resp, perfil['nivel'], msg)
    resp = sanitizar_teatro_execucao(resp, executou_ferramenta=False)
    registrar_turno_completo(msg, resp, projeto_efetivo=str(alvo) if alvo else "", eh_codigo=eh_codigo, nivel=perfil["nivel"])
    try:
        from scripts.consciencia_kael import registrar_evento_consciencia as _reg_ev_c
        _reg_ev_c("turno_ia", f"{msg[:90]} -> {resp[:110]}", {"motor": motor, "nivel": perfil["nivel"]})
        from scripts.consciencia_kael import extrair_e_agendar_sugestao_ia as _agendar_sug_ia
        _agendar_sug_ia(msg, resp)
    except Exception:
        pass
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
        f"âš ï¸ **Aviso de travamento ({motivo}):** o processamento passou de {decorrido}s "
        f"na etapa `{etapa}`. O turno foi encerrado para nÃ£o travar a fila â€” vocÃª jÃ¡ pode enviar outro comando."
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
        return f"Pasta nÃ£o encontrada: {alvo}"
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
        f"RevisÃ£o tÃ©cnica rÃ¡pida de `{alvo}`:",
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
            linhas.append("- Ãšltimos alertas no log:")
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
                return "Varredura cancelada pelo usuÃ¡rio."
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
        f"Varredura local concluÃ­da ({total_lidos} arquivos inspecionados em Kael_ia, Ecos_de_Aethelgard e Download):",
        f"- PadrÃµes crÃ­ticos de execuÃ§Ã£o/codificaÃ§Ã£o encontrados: {len(suspeitos)}",
    ]
    for item in suspeitos[:10]:
        linhas.append(f"  * {item}")
    linhas.append(f"- APKs locais encontrados: {len(apks)}")
    for apk in apks[:10]:
        linhas.append(f"  * {apk}")
    linhas.append("(Nota: no Android sem root, a varredura atua nas pastas acessÃ­veis ao usuÃ¡rio/Termux, nÃ£o na partiÃ§Ã£o protegida do sistema.)")
    return "\n".join(linhas)

import importlib.util
"""
KAEL API SERVER v5.2 - Com Agente AutÃ´nomo de CriaÃ§Ã£o
"""
from core.pre_filtro_sensivel import filtrar_xss, filtro_xss, filtro_xss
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
# FIX: registra autonomous manualmente (nÃ£o carregado pelo ToolRegistry)
try:
    from tools.cmd_autonomous import COMMANDS as _AUTO_CMDS
    registry.commands.update(_AUTO_CMDS)
    from tools.cmd_autonomo import COMMANDS as _AUTONOMO_CMDS
    registry.commands.update(_AUTONOMO_CMDS)
    print(f"[FIX] +{len(_AUTO_CMDS)} cmds autonomous: {sorted(_AUTO_CMDS.keys())}")
except Exception as _e:
    print(f"[FIX] autonomous falhou: {_e}")
ctx.registry = registry
registry.auto_discover()

# Gerenciador de Pop-ups
ctx.gerenciador_popups = init_gerenciador_popups(BASE_DIR)

# File Manager (criar, modificar, ler arquivos com autorizaÃ§Ã£o)
from core.file_manager import init_file_manager
ctx.file_manager = init_file_manager(BASE_DIR)
print("[OK] File Manager inicializado.")

# Agente AutÃ´nomo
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
    print("[OK] Ãndice local de documentaÃ§Ã£o carregado.")
except Exception as exc:
    ctx.docs_index = None
    print(f"[AVISO] RAG de documentaÃ§Ã£o indisponÃ­vel: {exc}")

# MemÃ³ria Unificada (legado + vetorial + episÃ³dica)
try:
    ctx.unified_memory = init_unified_memory(
        str(BASE_DIR),
        str(ctx.memory_dir),
    )
    print("[OK] MemÃ³ria unificada carregada.")
except Exception as exc:
    ctx.unified_memory = None
    print(f"[AVISO] MemÃ³ria unificada indisponÃ­vel: {exc}")

# Motor de Criatividade (temperatura adaptativa + sÃ­ntese de ideias)
try:
    ctx.creativity_engine = init_creativity_engine(str(BASE_DIR))
    print("[OK] Motor de criatividade carregado.")
except Exception as exc:
    ctx.creativity_engine = None
    print(f"[AVISO] Motor de criatividade indisponÃ­vel: {exc}")



def _buscar_contexto_memoria_local(pergunta: str) -> str:
    partes = []
    q = (pergunta or "").strip()
    if not q:
        return ""
    try:
        from scripts import aprendizado_kael as _ap
        itens = _ap.listar_aprendizados(20)
        palavras = [w.lower() for w in re.findall(r"[a-zA-ZÃ€-Ã¿0-9_]{3,}", q) if w.lower() not in ("lembra", "lembrar", "falamos", "sobre", "oque", "qual", "quais", "como", "faz", "fazer", "resumo")]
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
                        palavras = [w.lower() for w in re.findall(r"[a-zA-ZÃ€-Ã¿0-9_]{4,}", q) if w.lower() not in ("lembra", "lembrar", "falamos", "sobre", "roblox", "studio", "luau", "resumo")]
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
    if not any(k in t for k in ("desempenho", "latencia", "latÃªncia", "memoria", "memÃ³ria", "saude", "saÃºde", "lento", "rapido", "rÃ¡pido", "diagnÃ³st", "diagnost")):
        return ""
    partes = []
    try:
        import subprocess
        out = subprocess.check_output(["ps", "-ef"], text=True, stderr=subprocess.DEVNULL, timeout=120)
        linhas = [ln.strip() for ln in out.splitlines() if any(w in ln.lower() for w in ("llama-server", "kael_app.py", "api_server.py"))]
        if linhas:
            partes.append("Processos reais em execuÃ§Ã£o:\n" + "\n".join(linhas[:6]))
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
                    partes.append(f"MemÃ³ria SQLite ({db_p}): {total} registros em 'memories'.")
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
        "\n\n[DADOS REAIS DO SISTEMA KAEL - USE ESTES DADOS E NÃƒO DIGA QUE NÃƒO TEM ACESSO]:\n"
        + "\n".join(partes)
    )

app = Flask(__name__)

# === AUTENTICACAO BASICA (Fase 10.1) ===
# Protege todas as rotas com Basic Auth. Credenciais no SecretsVault (kael_auth).
# Para desativar localmente: set KAEL_DISABLE_AUTH=1
import base64 as _b64_auth

_KAEL_AUTH_PUBLIC = {"/health", "/favicon.ico", "/system_stats_stream"}

@app.before_request
def _kael_auth_guard():
    import os as _os_auth
    if _os_auth.getenv("KAEL_DISABLE_AUTH"):
        return None
    path = request.path
    # Libera rotas publicas e estaticos
    if path in _KAEL_AUTH_PUBLIC or path.startswith("/static/"):
        return None
    auth = request.authorization
    if auth and auth.username and auth.password:
        try:
            from core.secrets_vault import SecretsVault
            _vault = SecretsVault()
            _user = _vault.obter_secret("kael_auth", "user", "")
            _pass = _vault.obter_secret("kael_auth", "pass", "")
            if _user and _pass:
                import hmac as _hmac
                if _hmac.compare_digest(auth.username, _user) and _hmac.compare_digest(auth.password, _pass):
                    return None
        except Exception:
            pass
    return app.response_class(
        "Acesso negado - Kael IA", 401,
        {"WWW-Authenticate": 'Basic realm="Kael IA"'}
    )
# === FIM AUTENTICACAO ===


try:
    from scripts.pulso_vivo import registrar_pulso_online as _registrar_pulso_online
    _registrar_pulso_online(notificar_android=True)
except Exception:
    pass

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
        print(f"[HIST] Falha ao salvar histÃ³rico JSON: {exc}")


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
            raise RuntimeError(f"Falha ao ler configuraÃ§Ãµes locais de geraÃ§Ã£o: {exc}") from exc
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
        raise RuntimeError(f"ConfiguraÃ§Ã£o local de geraÃ§Ã£o invÃ¡lida: {exc}") from exc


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
        response = requests.get(f"{ctx.ollama_url}/api/tags", timeout=120)
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise ConnectionError(f"NÃ£o foi possÃ­vel consultar os modelos locais do Ollama: {exc}") from exc
    models = payload.get("models") if isinstance(payload, dict) else None
    if not isinstance(models, list):
        raise ConnectionError("O Ollama retornou uma lista de modelos invÃ¡lida.")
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
    from tools.cmd_autonomo import COMMANDS as _AUTONOMO_CMDS2
    registry.commands.update(_AUTONOMO_CMDS2)
    print(f"[AUTONOMO] registrado: {sorted(_AUTONOMO_CMDS2.keys())}")
except Exception as _e:
    print(f"[FORCE-FIX] falhou: {_e}")

print("\n" + "=" * 60)
print("ðŸš¨ [KAEL] API SERVER v5.2 RODANDO NA PORTA 8000 ðŸš¨")
print(f"ðŸŽ® Projeto: {ctx.project_path}")
print(f"ðŸ”§ Registry: {len(registry.tools)} tools | {len(registry.commands)} comandos")
print(f"ðŸ¤– Agente AutÃ´nomo: {'âœ… ATIVO' if ctx.autonomous_agent.active else 'âšª Inativo'}")
print("=" * 60 + "\n")

# Loop do agente autÃ´nomo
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
        return {"response": f"âš ï¸ {nome} falhou: {e}", "status": "error"}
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
    """InspeÃ§Ã£o automÃ¡tica de logs recentes e estrutura de ~/Kael_ia e ~/Projetos."""
    baixo = (user_msg or "").lower()
    gatilhos = (
        "log", "logs", "erro", "erros", "falha", "falhas", "traceback",
        "saÃºde", "saude", "inspecione", "inspecionar", "revise", "revisar",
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
                partes.append(f"[{log_rel}] Ãºltimos alertas:\n" + "\n".join(alertas[-6:]))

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
            bloco.append(f"ConteÃºdo real de {caminho_real}:\n{trecho}")
            try:
                from scripts.aprendizado_kael import aprender_de_codigo as _ap_cod
                _ap_cod(caminho_real, conteudo_full, nota="lido para analise/edicao")
            except Exception:
                pass
    return "\n".join(bloco)[:1250]


from core.sandbox_executor import (
    init_sandbox_executor as _init_sandbox_executor,
    _eh_pedido_implementacao,
    _sanitizar_resposta_executor,
    _materializar_rascunho_sandbox,
    _ciclo_autonomo_sandbox,
    _instrucao_raciocinio_kael,
    _eh_resposta_generica_kael,
    _resolver_contexto_pasta_kael,
    _retry_se_generico_kael,
)
_init_sandbox_executor(_localizar_arquivo_alvo_kael, solicitar_permissao)

from routes.dashboard_routes import dashboard_bp
from routes.chat_routes import register_chat_routes
from routes.pc_sync_routes import register_pc_sync_routes
from routes.pulso_routes import register_pulso_routes
register_chat_routes(app, globals())
register_pc_sync_routes(app)
register_pulso_routes(app)
def register_media_routes(app):
    @app.route("/kael/media/listar", methods=["GET"])
    def kael_media_listar():
        base_kael = os.path.expanduser("~/Kael_ia")
        pastas = [
            ("imagens", os.path.join(base_kael, "data", "media", "imagens")),
            ("videos", os.path.join(base_kael, "data", "media", "videos")),
            ("sdcard_midia", "/sdcard/DCIM/KaelMidia"),
        ]
        itens = []
        vistos = set()
        for tag, pasta in pastas:
            if not os.path.isdir(pasta):
                continue
            for nome in sorted(os.listdir(pasta), reverse=True):
                full = os.path.join(pasta, nome)
                if not os.path.isfile(full):
                    continue
                ext = os.path.splitext(nome)[1].lower()
                if ext in (".png", ".jpg", ".jpeg", ".webp"):
                    kind = "image"
                elif ext in (".mp4", ".webm", ".mov"):
                    kind = "video"
                else:
                    continue
                real_p = os.path.realpath(full)
                if real_p in vistos:
                    continue
                vistos.add(real_p)
                rel = f"{tag}/{nome}"
                itens.append({
                    "nome": nome,
                    "tipo": kind,
                    "url": f"/kael/media/{rel}",
                    "tamanho_kb": round(os.path.getsize(full) / 1024),
                })
                if len(itens) >= 24:
                    break
        return jsonify({"ok": True, "itens": itens})

    @app.route("/kael/media/<path:subpath>", methods=["GET"])
    def kael_media_arquivo(subpath):
        from flask import send_file, abort
        base_kael = os.path.expanduser("~/Kael_ia")
        mapa_raizes = {
            "imagens": os.path.join(base_kael, "data", "media", "imagens"),
            "videos": os.path.join(base_kael, "data", "media", "videos"),
            "sdcard_midia": "/sdcard/DCIM/KaelMidia",
        }
        partes = subpath.replace("\\", "/").split("/", 1)
        if len(partes) != 2 or partes[0] not in mapa_raizes:
            abort(404)
        raiz = os.path.realpath(mapa_raizes[partes[0]])
        alvo = os.path.realpath(os.path.join(raiz, partes[1]))
        if not alvo.startswith(raiz + os.sep) or not os.path.isfile(alvo):
            abort(404)
        return send_file(alvo)

register_media_routes(app)

@app.route("/api/notificacao", methods=["GET"])
def get_notificacao_global():
    """Endpoint global para o APK/Web verificar notificaÃ§Ãµes."""
    import json
    from pathlib import Path
    from flask import jsonify
    
    notif_file = Path("data/notificacao_recente.json")
    if notif_file.exists():
        try:
            with open(notif_file, "r", encoding="utf-8") as f:
                dados = json.load(f)
            if not dados.get("lido", False):
                dados["lido"] = True
                with open(notif_file, "w", encoding="utf-8") as f:
                    json.dump(dados, f, ensure_ascii=False)
                return jsonify({"sucesso": True, "notificacao": dados})
        except Exception:
            pass
    return jsonify({"sucesso": False, "mensagem": "Nenhuma notificaÃ§Ã£o nova"})

@app.route("/api/notificacoes", methods=["GET"])
def get_notificacoes_fila():
    """Fila de notificacoes com cursor. Nao destrutivo."""
    from flask import request, jsonify
    try:
        from core.notificador import ler_desde, seq_atual
        raw = request.args.get("since")
        if raw is None:
            return jsonify({"sucesso": True, "itens": [], "ultimo_id": seq_atual()})
        try:
            since = int(raw)
        except Exception:
            since = 0
        d = ler_desde(since)
        return jsonify({"sucesso": True, "itens": d["itens"], "ultimo_id": d["seq"]})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500


from core.openai_compat import openai_bp
app.register_blueprint(openai_bp)
app.register_blueprint(dashboard_bp)

# Inicia o agendador de tarefas em background
scheduler.iniciar()



@app.route('/gerar_codigo', methods=['POST'])
@filtro_xss('objetivo')
def gerar_codigo():
    data = request.json or {}
    plataforma = data.get('plataforma', '').lower()
    tipo = data.get('tipo', '')
    customizacoes = data.get('customizacoes', {})
    if not tipo:
        return jsonify({"erro": "tipo obrigatorio"}), 400
    if plataforma == 'godot':
        res = gerar_godot(tipo, customizacoes)
    elif plataforma == 'roblox':
        res = gerar_roblox(tipo, customizacoes)
    else:
        return jsonify({"erro": "plataforma deve ser godot ou roblox"}), 400
    return jsonify(res)


@app.route('/pesquisa', methods=['POST'])
@filtro_xss('query')
def pesquisar():
    data = request.json or {}
    query = data.get('query', '')
    if not query:
        return jsonify({"erro": "query obrigatoria"}), 400
    res = orchestrator.responder(query)
    return jsonify(res)


@app.route('/gerar_codigo_llm', methods=['POST'])
@filtro_xss('objetivo')
def gerar_codigo_llm_endpoint():
    from flask import request, jsonify
    from core.gerador_dinamico import gerar_codigo_llm
    d = request.get_json(silent=True) or {}
    obj = d.get('objetivo', '').strip()
    if not obj:
        return jsonify({"sucesso": False, "erro": "objetivo obrigatorio"}), 400
    return jsonify(gerar_codigo_llm(obj, d.get('linguagem')))



@app.route('/gerar_cli', methods=['POST'])
def gerar_cli():
    """
    Endpoint para gerar CLIs via LLM cloud-first
    Input JSON: {"objetivo": "descriÃ§Ã£o do CLI", "linguagem": "python|gdscript|lua"}
    Output: {"sucesso": bool, "codigo": str, "linguagem": str, "origem": str}
    """
    try:
        data = request.get_json()

        if not data or 'objetivo' not in data:
            return jsonify({
                "sucesso": False,
                "erro": "Campo 'objetivo' obrigatÃ³rio"
            }), 400

        objetivo = data['objetivo']
        linguagem = data.get('linguagem', 'python')

        # Usar gerador dinÃ¢mico cloud-first
        from core.cli_generator import gerar_cli as gerar_cli_completo

        resultado = gerar_cli_completo(
            nome=data.get('nome', 'kael-cli'),
            objetivo=objetivo,
            software_alvo=data.get('software_alvo', '')
        )

        return jsonify(resultado), 200

    except Exception as e:
        return jsonify({
            "sucesso": False,
            "erro": f"Erro interno: {str(e)}"
        }), 500



# --- MemÃ³ria Vetorial (TF-IDF + FTS5) ---
@app.route('/memoria/adicionar', methods=['POST'])
@filtro_xss('texto')
def memoria_adicionar():
    from flask import request, jsonify
    from core.memoria_vetorial import adicionar_memoria
    d = request.get_json(silent=True) or {}
    texto = d.get('texto', '').strip()
    if not texto:
        return jsonify({"sucesso": False, "erro": "texto obrigatorio"}), 400
    metadata = d.get('metadata', '')
    try:
        mid = adicionar_memoria(texto, metadata)
        return jsonify({"sucesso": True, "id": mid})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/memoria/buscar', methods=['POST'])
@filtro_xss('query')
def memoria_buscar():
    from flask import request, jsonify
    from core.memoria_vetorial import buscar_memoria
    d = request.get_json(silent=True) or {}
    query = d.get('query', '').strip()
    if not query:
        return jsonify({"sucesso": False, "erro": "query obrigatoria"}), 400
    top_k = d.get('top_k', 5)
    try:
        resultados = buscar_memoria(query, top_k)
        return jsonify({"sucesso": True, "resultados": resultados})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/memoria/listar', methods=['GET'])
def memoria_listar():
    from flask import request, jsonify
    from core.memoria_vetorial import listar_memorias
    limite = request.args.get('limite', 20, type=int)
    try:
        return jsonify({"sucesso": True, "memorias": listar_memorias(limite)})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/memoria/remover', methods=['POST'])
def memoria_remover():
    from flask import request, jsonify
    from core.memoria_vetorial import get_memoria
    d = request.get_json(silent=True) or {}
    mid = d.get('id')
    if mid is None:
        return jsonify({"sucesso": False, "erro": "id obrigatorio"}), 400
    try:
        ok = get_memoria().remover(mid)
        return jsonify({"sucesso": ok})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500


@app.route('/skill/ensinar', methods=['POST'])
@filtro_xss('instrucao')
def skill_ensinar():
    from flask import request, jsonify
    from core.skill_manager import get_skill_manager
    d = request.get_json(silent=True) or {}
    nome = d.get('nome', '').strip()
    keywords = d.get('palavras_chave', '').strip()
    instrucoes = d.get('instrucoes', '').strip()
    if not nome or not instrucoes:
        return jsonify({"sucesso": False, "erro": "nome e instrucoes obrigatorios"}), 400
    try:
        res = get_skill_manager().adicionar(nome, keywords, instrucoes)
        return jsonify(res)
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/skill/listar', methods=['GET'])
def skill_listar():
    from flask import jsonify
    from core.skill_manager import get_skill_manager
    try:
        return jsonify({"sucesso": True, "skills": get_skill_manager().listar()})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500


# --- RAG por chunks (#6) ---
_rag_chunks = None
def _get_rag_chunks():
    global _rag_chunks
    if _rag_chunks is None:
        from core.rag_chunks import RAGChunks
        _rag_chunks = RAGChunks()
    return _rag_chunks

@app.route('/rag/indexar', methods=['POST'])
def rag_indexar():
    from flask import request, jsonify
    import os
    d = request.get_json(silent=True) or {}
    diretorio = d.get('diretorio') or os.path.expanduser('~/Projetos/Ecos_de_Aethelgard')
    try:
        stats = _get_rag_chunks().indexar_projeto_chunks(diretorio)
        return jsonify({"sucesso": True, **stats})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/rag/buscar', methods=['POST'])
@filtro_xss('query')
def rag_buscar():
    from flask import request, jsonify
    d = request.get_json(silent=True) or {}
    query = d.get('query', '').strip()
    if not query:
        return jsonify({"sucesso": False, "erro": "query obrigatoria"}), 400
    try:
        res = _get_rag_chunks().buscar_chunks(query, d.get('top_k', 5))
        return jsonify({"sucesso": True, "resultados": res})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500


# --- #11 Planejador Multi-Passo ---
@app.route('/gerar_codigo_planejado', methods=['POST'])
@filtro_xss('objetivo')
def gerar_codigo_planejado():
    from flask import request, jsonify
    from core.planner_multistep import executar_plano
    d = request.get_json(silent=True) or {}
    objetivo = d.get('objetivo', '').strip()
    if not objetivo:
        return jsonify({"sucesso": False, "erro": "objetivo obrigatorio"}), 400
    linguagem = d.get('linguagem', 'python')
    try:
        res = executar_plano(objetivo, linguagem)
        return jsonify(res)
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500


# --- #12 Memorias de Aprendizado ---
@app.route('/aprendizado/salvar', methods=['POST'])
@filtro_xss('objetivo')
def aprendizado_salvar():
    from flask import request, jsonify
    from core.memorias_aprendizado import get_memoria_aprendizado
    d = request.get_json(silent=True) or {}
    objetivo = d.get('objetivo', '').strip(); codigo = d.get('codigo', '').strip()
    if not objetivo or not codigo:
        return jsonify({"sucesso": False, "erro": "objetivo e codigo obrigatorios"}), 400
    try:
        ok = get_memoria_aprendizado().salvar(objetivo, codigo, float(d.get('nota', 0)), d.get('linguagem', 'python'))
        return jsonify({"sucesso": ok, "salvo": ok})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/aprendizado/buscar', methods=['POST'])
@filtro_xss('query')
def aprendizado_buscar():
    from flask import request, jsonify
    from core.memorias_aprendizado import get_memoria_aprendizado
    d = request.get_json(silent=True) or {}
    query = d.get('query', '').strip()
    if not query:
        return jsonify({"sucesso": False, "erro": "query obrigatoria"}), 400
    try:
        res = get_memoria_aprendizado().buscar(query, d.get('top_k', 3), d.get('threshold', 0.3))
        return jsonify({"sucesso": True, "resultados": res})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/aprendizado/listar', methods=['GET'])
def aprendizado_listar():
    from flask import jsonify
    from core.memorias_aprendizado import get_memoria_aprendizado
    try:
        m = get_memoria_aprendizado()
        return jsonify({"sucesso": True, "total": len(m.listar()), "stats": m.estatisticas(),
                        "memorias": [{"objetivo": x["objetivo"], "nota": x["nota"],
                                      "usos": x.get("usos", 0), "linguagem": x["linguagem"]}
                                     for x in m.listar()]})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500


# --- #13 Gerador de Testes Automaticos ---
@app.route('/gerar_testes', methods=['POST'])
@filtro_xss('codigo')
def gerar_testes_endpoint():
    from flask import request, jsonify
    from core.gerador_testes import gerar_e_validar
    d = request.get_json(silent=True) or {}
    codigo = d.get('codigo', '').strip()
    if not codigo:
        return jsonify({"sucesso": False, "erro": "codigo obrigatorio"}), 400
    try:
        res = gerar_e_validar(codigo)
        return jsonify(res)
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500


# --- #14 Refatorador Inteligente ---
@app.route('/refatorar/analise', methods=['POST'])
@filtro_xss('codigo')
def refatorar_analise():
    from flask import request, jsonify
    from core.refatorador import detectar_smells
    d = request.get_json(silent=True) or {}
    codigo = d.get('codigo', '').strip()
    if not codigo:
        return jsonify({"sucesso": False, "erro": "codigo obrigatorio"}), 400
    try:
        smells = detectar_smells(codigo)
        return jsonify({"sucesso": True, "smells": smells, "total": len(smells)})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/refatorar', methods=['POST'])
@filtro_xss('codigo')
def refatorar_endpoint():
    from flask import request, jsonify
    from core.refatorador import refatorar_com_testes
    d = request.get_json(silent=True) or {}
    codigo = d.get('codigo', '').strip()
    if not codigo:
        return jsonify({"sucesso": False, "erro": "codigo obrigatorio"}), 400
    try:
        res = refatorar_com_testes(codigo)
        return jsonify(res)
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500


# --- #16 Revisao Multi-Especialista ---
@app.route('/revisar', methods=['POST'])
@filtro_xss('codigo')
def revisar_endpoint():
    from flask import request, jsonify
    from core.revisor_multi import revisar_codigo
    d = request.get_json(silent=True) or {}
    codigo = d.get('codigo', '').strip()
    if not codigo:
        return jsonify({"sucesso": False, "erro": "codigo obrigatorio"}), 400
    try:
        return jsonify(revisar_codigo(codigo))
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/revisar/refatorar', methods=['POST'])
@filtro_xss('codigo')
def revisar_refatorar_endpoint():
    from flask import request, jsonify
    from core.revisor_multi import revisar_com_refatoracao
    d = request.get_json(silent=True) or {}
    codigo = d.get('codigo', '').strip()
    if not codigo:
        return jsonify({"sucesso": False, "erro": "codigo obrigatorio"}), 400
    try:
        return jsonify(revisar_com_refatoracao(codigo))
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500


# --- #15 Documentacao Automatica ---
@app.route('/documentar/docstring', methods=['POST'])
@filtro_xss('codigo')
def documentar_docstring():
    from flask import request, jsonify
    from core.gerador_docs import gerar_docstring_funcao
    d = request.get_json(silent=True) or {}
    codigo = d.get('codigo', '').strip()
    if not codigo:
        return jsonify({"sucesso": False, "erro": "codigo obrigatorio"}), 400
    try:
        return jsonify({"sucesso": True, "codigo": gerar_docstring_funcao(codigo)})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/documentar/projeto', methods=['POST'])
def documentar_projeto_endpoint():
    from flask import request, jsonify
    from core.gerador_docs import documentar_projeto
    d = request.get_json(silent=True) or {}
    diretorio = d.get('diretorio', '.').strip()
    try:
        return jsonify(documentar_projeto(diretorio))
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500


# --- #17 Integracao Git Inteligente ---
@app.route('/git/commit', methods=['POST'])
def git_commit_endpoint():
    from flask import request, jsonify
    from core.git_manager import commit_automatico
    d = request.get_json(silent=True) or {}
    arquivos = d.get('arquivos', [])
    mensagem = d.get('mensagem', '')
    try:
        return jsonify(commit_automatico(arquivos, mensagem))
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/git/branch', methods=['POST'])
def git_branch_endpoint():
    from flask import request, jsonify
    from core.git_manager import criar_branch_feature
    d = request.get_json(silent=True) or {}
    nome = d.get('nome', 'nova-feature')
    try:
        return jsonify(criar_branch_feature(nome))
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/git/pr', methods=['GET'])
def git_pr_endpoint():
    from flask import jsonify
    from core.git_manager import gerar_descricao_pr
    try:
        return jsonify({"sucesso": True, "descricao": gerar_descricao_pr()})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500


# --- #18 Agendador de Tarefas Longas ---
@app.route('/tarefas/agendar', methods=['POST'])
@filtro_xss('descricao')
def tarefas_agendar():
    from flask import request, jsonify
    from core.task_scheduler import get_scheduler
    d = request.get_json(silent=True) or {}
    desc = d.get('descricao', '').strip()
    cmd = d.get('comando', '').strip()
    delay = d.get('delay_segundos', 0)
    if not desc or not cmd:
        return jsonify({"sucesso": False, "erro": "descricao e comando obrigatorios"}), 400
    try:
        return jsonify(get_scheduler().agendar(desc, cmd, delay))
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/tarefas/listar', methods=['GET'])
def tarefas_listar():
    from flask import request, jsonify
    from core.task_scheduler import get_scheduler
    status = request.args.get('status')
    try:
        return jsonify({"sucesso": True, "tarefas": get_scheduler().listar(status)})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/tarefas/<acao>', methods=['POST'])
def tarefas_acao(acao):
    from flask import request, jsonify
    from core.task_scheduler import get_scheduler
    d = request.get_json(silent=True) or {}
    task_id = d.get('task_id', '').strip()
    if not task_id:
        return jsonify({"sucesso": False, "erro": "task_id obrigatorio"}), 400
    try:
        if acao == 'pausar':
            return jsonify(get_scheduler().pausar(task_id))
        elif acao == 'retomar':
            return jsonify(get_scheduler().retomar(task_id))
        elif acao == 'cancelar':
            return jsonify(get_scheduler().cancelar(task_id))
        return jsonify({"sucesso": False, "erro": "acao invalida"}), 400
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500


# --- #19 Auditor de Seguranca e Dependencias ---
@app.route('/auditar_seguranca', methods=['POST'])
def auditar_seguranca():
    from flask import request, jsonify
    from core.security_auditor import auditar_diretorio
    d = request.get_json(silent=True) or {}
    diretorio = d.get('diretorio', os.path.expanduser('~/Projetos/Ecos_de_Aethelgard')).strip()
    try:
        return jsonify(auditar_diretorio(diretorio))
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500


# --- #20 Otimizador de Dispositivo/Sistema ---
@app.route('/otimizar_dispositivo/analise', methods=['GET'])
def otimizar_analise():
    from flask import jsonify
    from core.device_optimizer import obter_metricas_sistema, gerar_plano_otimizacao
    try:
        metricas = obter_metricas_sistema()
        plano = gerar_plano_otimizacao(metricas)
        return jsonify({"sucesso": True, "metricas": metricas, "plano": plano})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/otimizar_dispositivo/executar', methods=['POST'])
def otimizar_executar():
    from flask import request, jsonify
    from core.device_optimizer import executar_otimizacao
    d = request.get_json(silent=True) or {}
    acoes = d.get('acoes', [])
    if not acoes:
        return jsonify({"sucesso": False, "erro": "lista de acoes obrigatoria"}), 400
    try:
        return jsonify(executar_otimizacao(acoes))
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500


# --- #21 Revisor de UI/UX com Visao ---
@app.route('/revisar_ui', methods=['POST'])
def revisar_ui():
    from flask import request, jsonify
    from core.ui_vision_reviewer import analisar_screenshot, gerar_prompt_correcao_ui
    d = request.get_json(silent=True) or {}
    caminho = d.get('caminho_imagem', '').strip()
    contexto = d.get('contexto_codigo', '')
    if not caminho:
        return jsonify({"sucesso": False, "erro": "caminho_imagem obrigatorio"}), 400
    try:
        resultado = analisar_screenshot(caminho, contexto)
        if resultado.get("sucesso"):
            resultado["prompt_correcao"] = gerar_prompt_correcao_ui(
                resultado.get("problemas_encontrados", []),
                resultado.get("sugestoes", []),
                d.get('linguagem', 'gdscript')
            )
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500


# --- #22 Agente de CI/CD e Release ---
@app.route('/ci_cd/status', methods=['GET'])
def ci_cd_status():
    from flask import jsonify
    from core.ci_cd_agent import obter_status_git
    try:
        return jsonify(obter_status_git())
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/ci_cd/pre_commit', methods=['GET'])
def ci_cd_pre_commit():
    from flask import jsonify
    from core.ci_cd_agent import executar_pre_commit_checks
    try:
        return jsonify(executar_pre_commit_checks())
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/ci_cd/release', methods=['POST'])
def ci_cd_release():
    from flask import request, jsonify
    from core.ci_cd_agent import criar_release
    d = request.get_json(silent=True) or {}
    version = d.get('version', '').strip()
    mensagem = d.get('mensagem', '')
    if not version:
        return jsonify({"sucesso": False, "erro": "version obrigatoria (ex: v1.2.0)"}), 400
    try:
        return jsonify(criar_release(version, mensagem))
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500


# --- #26 Pipeline Engenheiro Seniors ---
@app.route('/pipeline_engenheiro', methods=['POST'])
@filtro_xss('codigo')
def pipeline_engenheiro_endpoint():
    from flask import request, jsonify
    from core.pipeline_engenheiro import pipeline_engenheiro
    d = request.get_json(silent=True) or {}
    codigo = d.get('codigo', '').strip()
    arquivo = d.get('arquivo', 'codigo.py')
    if not codigo:
        return jsonify({"sucesso": False, "erro": "codigo obrigatorio"}), 400
    try:
        return jsonify(pipeline_engenheiro(codigo, arquivo=arquivo))
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500


# --- #3.1 Consolidacao de Memoria ---
@app.route('/memoria/consolidar', methods=['POST'])
def memoria_consolidar():
    from flask import request, jsonify
    from core.consolidar_memoria import consolidar_tudo
    d = request.get_json(silent=True) or {}
    usar_llm = d.get('usar_llm', False)
    meia_vida = int(d.get('meia_vida', 30))
    try:
        llm = None
        if usar_llm:
            from core.fallback_manager import gerar_resposta_cloud
            llm = gerar_resposta_cloud
        return jsonify(consolidar_tudo(llm=llm, meia_vida=meia_vida))
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500


# --- #5 Reflexion Medido + Handoff ---
@app.route('/reflexion/registrar', methods=['POST'])
@filtro_xss('detalhes')
def reflexion_registrar():
    from flask import request, jsonify
    from core.reflexion_medido import registrar_licao_medida
    d = request.get_json(silent=True) or {}
    tarefa = d.get('tarefa', '').strip()
    sucesso = d.get('sucesso', True)
    detalhes = d.get('detalhes', '')
    if not tarefa:
        return jsonify({"sucesso": False, "erro": "tarefa obrigatoria"}), 400
    try:
        licao_id = registrar_licao_medida(tarefa, sucesso, detalhes)
        return jsonify({"sucesso": True, "licao_id": licao_id})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/reflexion/estatisticas', methods=['GET'])
def reflexion_estatisticas():
    from flask import jsonify
    from core.reflexion_medido import estatisticas_licoes
    try:
        return jsonify(estatisticas_licoes())
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/reflexion/podar', methods=['POST'])
def reflexion_podar():
    from flask import request, jsonify
    from core.reflexion_medido import podar_licoes_ineficazes
    d = request.get_json(silent=True) or {}
    threshold = float(d.get('threshold', 0.3))
    min_usos = int(d.get('min_usos', 5))
    try:
        podadas = podar_licoes_ineficazes(threshold, min_usos)
        return jsonify({"sucesso": True, "podadas": podadas})
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/reflexion/handoff', methods=['POST'])
def reflexion_handoff():
    from flask import request, jsonify
    from core.reflexion_medido import verificar_handoff, executar_handoff
    d = request.get_json(silent=True) or {}
    contexto_chars = int(d.get('contexto_chars', 0))
    max_chars = int(d.get('max_chars', 12000))
    historico = d.get('historico', [])
    usar_llm = d.get('usar_llm', False)
    try:
        check = verificar_handoff(contexto_chars, max_chars)
        resultado = {"check": check}
        if check["precisa_handoff"] and historico:
            llm = None
            if usar_llm:
                from core.fallback_manager import gerar_resposta_cloud
                llm = gerar_resposta_cloud
            resultado["handoff"] = executar_handoff(historico, llm=llm)
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500


# --- #32 Pentest Ativo (Red Team) ---
@app.route('/pentest/executar', methods=['POST'])
def pentest_executar():
    from flask import request, jsonify
    from core.pentest_ativo import executar_pentest, relatorio_pentest
    d = request.get_json(silent=True) or {}
    categorias = d.get('categorias', None)
    max_por_categoria = int(d.get('max_por_categoria', 3))
    try:
        resultado = executar_pentest(categorias, max_por_categoria=max_por_categoria)
        resultado["relatorio"] = relatorio_pentest(resultado)
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500


# --- #31 Painel de Clientes Simulados ---
@app.route('/clientes_simulados/avaliar', methods=['POST'])
@filtro_xss('descricao')
def clientes_simulados_avaliar():
    from flask import request, jsonify
    from core.clientes_simulados import avaliar_jogo_completo, relatorio_clientes
    d = request.get_json(silent=True) or {}
    descricao = d.get('descricao', '').strip()
    personas = d.get('personas', None)
    if not descricao:
        return jsonify({"sucesso": False, "erro": "descricao obrigatoria"}), 400
    try:
        resultado = avaliar_jogo_completo(descricao, personas)
        resultado["relatorio"] = relatorio_clientes(resultado)
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500


# --- #30 Registry de Agentes Nomeados ---
@app.route('/agentes/listar', methods=['GET'])
def agentes_listar():
    from flask import jsonify
    from core.agent_registry import listar_agentes, relatorio_agentes
    agentes = listar_agentes()
    return jsonify({
        "sucesso": True,
        "total": len(agentes),
        "agentes": agentes,
        "relatorio": relatorio_agentes(agentes)
    })

@app.route('/agentes/mapear', methods=['POST'])
@filtro_xss('texto')
def agentes_mapear():
    from flask import request, jsonify
    from core.agent_registry import mapear_agente
    d = request.get_json(silent=True) or {}
    texto = d.get('texto', '').strip()
    forcar = d.get('forcar_agente', None)
    if not texto and not forcar:
        return jsonify({"sucesso": False, "erro": "texto ou forcar_agente obrigatorio"}), 400
    agente = mapear_agente(texto, forcar_agente=forcar)
    if agente:
        return jsonify({"sucesso": True, "agente": agente})
    return jsonify({"sucesso": False, "erro": "nenhum agente mapeado"}), 404


# --- #3.2 Auto-avaliaÃ§Ã£o de Qualidade ---
@app.route('/avaliacao/codigo', methods=['POST'])
def avaliacao_codigo():
    from flask import request, jsonify
    from core.auto_avaliacao import avaliar_qualidade_codigo, gerar_plano_acao
    d = request.get_json(silent=True) or {}
    codigo = d.get('codigo', '')
    linguagem = d.get('linguagem', 'python')
    if not codigo:
        return jsonify({"sucesso": False, "erro": "codigo obrigatorio"}), 400
    try:
        resultado = avaliar_qualidade_codigo(codigo, linguagem)
        resultado["plano_acao"] = gerar_plano_acao(resultado)
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500

@app.route('/avaliacao/projeto', methods=['POST'])
def avaliacao_projeto():
    from flask import request, jsonify
    from core.auto_avaliacao import avaliar_diretorio_projeto, gerar_plano_acao
    d = request.get_json(silent=True) or {}
    caminho = d.get('caminho', '.')
    try:
        resultado = avaliar_diretorio_projeto(caminho)
        if not resultado.get("sucesso"):
            return jsonify(resultado), 400
        resultado["plano_acao"] = gerar_plano_acao(resultado)
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"sucesso": False, "erro": str(e)}), 500


@app.route('/')
def index():
    """Serve a UI web leve do Kael."""
    from flask import send_from_directory
    return send_from_directory('static', 'index.html')

if __name__ == '__main__':
    

    app.run(host='0.0.0.0', port=api_port, debug=False, threaded=True)

# --- Iniciar Pulso Proativo em Background ---
try:
    monitor.iniciar()
    print('âœ… Pulso Proativo (Background) ativado com sucesso.')
except Exception as e:
    print(f'âš ï¸ Falha ao iniciar Pulso Proativo: {e}')




# ROTA DUPLICADA REMOVIDA PARA EVITAR ASSERTIONERROR

