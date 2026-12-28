"""Loop unificado do agente Kael: Pensar -> Chamar Ferramenta -> Observar.

Substitui os caminhos autônomos fragmentados (react_loop manual, executor NL
quebrado). Usa function calling nativo quando o provedor suporta; caso
contrário, protocolo JSON de fallback. Toda execução passa pelo ToolCatalog
(tool_guard + raízes permitidas). Emite eventos para SSE e persiste estado
em data/ultimo_autonomo.json para consultas de status no chat.
"""
import json
from pathlib import Path

from agent.llm import LLMClient, extrair_json_acao
from agent.tools import ToolCatalog

BASE_DIR = Path(__file__).resolve().parent.parent
ESTADO_PATH = BASE_DIR / "data" / "ultimo_autonomo.json"

MAX_ITERACOES = 12
ORCAMENTO_FALHAS = 3
LIMITE_REPETICAO = 3
EXTENSOES_CODIGO = (".py", ".gd", ".lua", ".luau", ".cs")

SISTEMA_AGENTE = (
    "Você é o Kael, agente autônomo de engenharia de software. Você executa tarefas "
    "passo a passo usando as ferramentas fornecidas; nunca pede ao usuário para "
    "copiar, colar ou executar código manualmente.\n"
    "REGRAS DE FIDELIDADE (obrigatórias):\n"
    "- Use EXATAMENTE o caminho e o conteúdo pedidos no objetivo. Não invente nomes nem conteúdo.\n"
    "- Expand ~ nos caminhos. Para corrigir arquivo existente: PRIMEIRO ler_arquivo, "
    "depois escrever_arquivo com a mudança mínima preservando o restante.\n"
    "- Antes de concluir, confirme com ler_arquivo ou listar_diretorio que o resultado "
    "existe no caminho pedido.\n"
    "- Se uma ferramenta falhar, leia o erro e tente outra abordagem; não repita a mesma chamada.\n"
    "- Ao terminar, responda em português com um resumo objetivo do que foi feito e verificado."
)

_PROTOCOLO_JSON = (
    "\nNeste modo sem function calling, responda APENAS com JSON válido:\n"
    '{"pensamento": "...", "acao": "nome_da_ferramenta", "args": {...}, "finalizado": false}\n'
    'Quando a tarefa estiver completa: {"pensamento": "...", "finalizado": true, "resultado": "resumo"}'
)


def _emitir(on_event, tipo: str, texto: str, **extra):
    if on_event:
        try:
            on_event({"type": tipo, "text": texto, **extra})
        except Exception:
            pass


def _salvar_estado(status: str, resultado: str = ""):
    try:
        ESTADO_PATH.parent.mkdir(parents=True, exist_ok=True)
        ESTADO_PATH.write_text(
            json.dumps({"status": status, "resultado": str(resultado)[:1500]}, ensure_ascii=False),
            encoding="utf-8",
        )
    except Exception:
        pass


def _contexto_rag(objetivo: str) -> str:
    try:
        from core.semantic_search import SemanticSearch
        rag = SemanticSearch()
        resultados = rag.buscar(objetivo, top_k=3)
        linhas = [f"  • {doc.get('text', '')[:150]}" for doc, score in (resultados or []) if score > 0.1]
        if linhas:
            return "Experiências passadas relevantes:\n" + "\n".join(linhas)
    except Exception:
        pass
    return ""


def _verificar_arquivo_escrito(catalog: ToolCatalog, args: dict, res: dict) -> dict | None:
    caminho = str(res.get("caminho") or args.get("caminho") or "")
    if not caminho.lower().endswith(EXTENSOES_CODIGO):
        return None
    verificacao = catalog.executar("validar_codigo", {"caminho": caminho})
    if not verificacao.get("sucesso"):
        return None
    return {"caminho": caminho, "verificado": verificacao.get("verificado"), "detalhes": verificacao.get("detalhes")}


def executar_tarefa(objetivo: str, contexto: str = "", max_iteracoes: int = MAX_ITERACOES,
                    on_event=None, llm=None, catalog: ToolCatalog | None = None,
                    should_cancel=None, persistir_estado: bool = True) -> dict:
    """Executa um objetivo com o loop do agente. Retorna dict compatível com react_loop."""
    objetivo = str(objetivo or "").strip()
    if not objetivo:
        return {"success": False, "erro": "objetivo vazio", "iteracoes": 0, "historico": []}

    llm = llm or LLMClient()
    catalog = catalog or ToolCatalog()
    tools = catalog.openai_tools()

    partes = [f"Objetivo: {objetivo}"]
    if contexto:
        partes.append(f"Contexto adicional: {contexto}")
    rag_txt = _contexto_rag(objetivo)
    if rag_txt:
        partes.append(rag_txt)

    sistema = SISTEMA_AGENTE
    messages = [{"role": "system", "content": sistema},
                {"role": "user", "content": "\n\n".join(partes)}]

    historico = []
    falhas_consecutivas = 0
    contagem_acoes = {}
    protocolo_json = False
    origem = "?"

    if persistir_estado:
        _salvar_estado("rodando", "Tarefa iniciada: " + objetivo[:120])
        _emitir(on_event, "thinking", f"Objetivo: {objetivo}")

    for i in range(1, max_iteracoes + 1):
        if should_cancel and should_cancel():
            if persistir_estado:
                _salvar_estado("cancelado", objetivo[:120])
            _emitir(on_event, "done", "Tarefa cancelada pelo usuário.")
            return {"success": False, "erro": "cancelado", "iteracoes": i, "historico": historico}

        try:
            resp = llm.chat(messages, tools=None if protocolo_json else tools)
        except Exception as e:
            if persistir_estado:
                _salvar_estado("erro", str(e))
            _emitir(on_event, "error", f"Falha no LLM: {e}")
            return {"success": False, "erro": f"LLM indisponível: {e}", "iteracoes": i, "historico": historico}

        origem = resp.get("origem", origem)
        conteudo = (resp.get("content") or "").strip()
        calls = resp.get("tool_calls") or []

        # Fallback: provedor sem function calling -> protocolo JSON em texto
        if not calls and resp.get("protocolo") == "json":
            acao_json = extrair_json_acao(conteudo)
            if acao_json is None:
                if conteudo:
                    break  # modelo respondeu direto; trata como resposta final
                _emitir(on_event, "thinking", f"[{i}] resposta vazia, tentando novamente")
                continue
            if not protocolo_json:
                protocolo_json = True
                messages[0]["content"] = sistema + _PROTOCOLO_JSON + (
                    "\nFerramentas disponíveis: " + ", ".join(catalog.nomes())
                )
            if acao_json.get("finalizado"):
                conteudo = str(acao_json.get("resultado") or "Tarefa concluída.")
                break
            if acao_json.get("pensamento"):
                _emitir(on_event, "thinking", str(acao_json["pensamento"])[:400])
            nome = str(acao_json.get("acao") or "")
            if nome:
                calls = [{"id": f"json_{i}", "name": nome, "arguments": acao_json.get("args") or {}}]
            else:
                continue

        if not calls:
            break  # resposta final do modelo (protocolo nativo)

        if conteudo:
            _emitir(on_event, "thinking", conteudo[:400])

        if protocolo_json:
            messages.append({"role": "assistant", "content": conteudo or json.dumps(
                {"acao": calls[0]["name"], "args": calls[0]["arguments"]}, ensure_ascii=False)})
        else:
            messages.append({
                "role": "assistant", "content": conteudo or None,
                "tool_calls": [{"id": c["id"], "type": "function",
                                "function": {"name": c["name"],
                                             "arguments": json.dumps(c["arguments"], ensure_ascii=False)}}
                               for c in calls],
            })

        for call in calls:
            nome, args = call["name"], call["arguments"]
            assinatura = nome + ":" + json.dumps(args, sort_keys=True, ensure_ascii=False)
            contagem_acoes[assinatura] = contagem_acoes.get(assinatura, 0) + 1
            if contagem_acoes[assinatura] > LIMITE_REPETICAO:
                msg = f"Ação '{nome}' repetida {LIMITE_REPETICAO}x sem progresso; tarefa pausada."
                if persistir_estado:
                    _salvar_estado("falhou", msg)
                _emitir(on_event, "error", msg)
                return {"success": False, "erro": msg, "iteracoes": i, "historico": historico}

            _emitir(on_event, "tool_call", f"{nome}({json.dumps(args, ensure_ascii=False)[:200]})",
                    tool=nome, args=args)
            res = catalog.executar(nome, args)

            observacao = res
            if nome == "escrever_arquivo" and res.get("sucesso"):
                verificacao = _verificar_arquivo_escrito(catalog, args, res)
                if verificacao is not None:
                    observacao = {**res, "verificacao": verificacao}
                    _emitir(on_event, "tool_result",
                            f"verify-first {Path(verificacao['caminho']).name}: "
                            + ("OK" if verificacao["verificado"] else "REPROVADO"),
                            tool="validar_codigo")

            resumo = json.dumps(observacao, ensure_ascii=False)[:600]
            _emitir(on_event, "tool_result", f"{nome} -> {resumo}", tool=nome)
            historico.append({"iteracao": i, "acao": nome, "args": args, "resultado": res})

            if res.get("sucesso"):
                falhas_consecutivas = 0
            else:
                falhas_consecutivas += 1

            if protocolo_json:
                messages.append({"role": "user", "content":
                                 f"Resultado de {nome}: {json.dumps(observacao, ensure_ascii=False)[:2000]}"})
            else:
                messages.append({"role": "tool", "tool_call_id": call["id"],
                                 "content": json.dumps(observacao, ensure_ascii=False)[:2000]})

        if falhas_consecutivas >= ORCAMENTO_FALHAS:
            msg = f"{ORCAMENTO_FALHAS} falhas consecutivas de ferramentas; tarefa pausada para revisão."
            if persistir_estado:
                _salvar_estado("falhou", msg)
            _emitir(on_event, "error", msg)
            return {"success": False, "erro": msg, "iteracoes": i, "historico": historico}
    else:
        msg = f"Máximo de iterações atingido ({max_iteracoes})"
        if persistir_estado:
            _salvar_estado("falhou", msg)
        _emitir(on_event, "error", msg)
        return {"success": False, "erro": msg, "iteracoes": max_iteracoes, "historico": historico}

    resultado = conteudo or "Tarefa concluída."
    if persistir_estado:
        _salvar_estado("sucesso", resultado)
    _emitir(on_event, "done", resultado)
    return {"success": True, "resultado": resultado, "iteracoes": i,
            "historico": historico, "origem": origem}
