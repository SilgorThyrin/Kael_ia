# ARQUITETURA KAEL IA

## ✅ Fase 9: Agente Unificado (2026-12-29)
- Núcleo `agent/` (llm.py, tools.py, loop.py): loop Pensar→Agir→Observar com function calling nativo + fallback JSON
- Catálogo único de 9 ferramentas com tool_guard, raízes permitidas e allowlist sem shell
- /chat e /chat/stream integrados ao agente (progresso SSE em tempo real + cancelamento)
- Wrappers legados (react_loop, kael_executor, natural_language_executor) delegam ao núcleo
- Bugs corrigidos: tarefa de código em background, executar_tarefa_inteligente ausente (scheduler), camada NL que devolvia dict como reply
- Limpeza: 27 scripts de patch + 6 backups removidos; .pyc fora do versionamento
- Testes: tests/test_agent_core.py (24 testes novos) + suíte legada restaurada (319)
- Recuperação: projeto completo restaurado do commit órfão 6f13b0c (merge 44b63b1)
**Ultima atualizacao:** 14/Dez/2026 | **Commit:** 8c4f185

## Visao Geral
Agente autonomo de desenvolvimento de jogos (Godot/Roblox) com:
- Geracao de codigo GDScript/Luau com validacao
- Busca web resiliente (Scrapling + DuckDuckGo)
- RAG local (SQLite FTS5) com indexacao automatica
- Mixture of Agents (Groq/Gemini/NVIDIA)
- APIs publicas (clima, financas, jogos, Stack Overflow)
- Loop autonomo com auto-correcao e creative feedback
- Persistencia distribuida com fcntl.flock

## Endpoints da API

### POST /gerar_codigo
Gera codigo GDScript/Luau com validacao.
Body: plataforma, tipo, customizacoes

### POST /pesquisa
Busca inteligente: RAG->Web->APIs->LLMs.
Body: query

### POST /chat
Chat principal com comandos /tarefa, /pesquisa.
Body: message

## Fluxo de Decisao (Orchestrator)
1. RAG local (FTS5) com auto-correcao (limiar 0.5)
2. APIs publicas (clima, financas, jogos) por keywords
3. Web search (DuckDuckGo via Scrapling) com indexacao
4. Mixture of Agents (Groq/Gemini/NVIDIA) ultimo recurso

## Persistencia Distribuida
- fcntl.flock(LOCK_SH) para leitura compartilhada
- fcntl.flock(LOCK_EX) para escrita exclusiva
- Merge de ideias do disco antes de salvar
- Write atomico com tempfile + os.replace
- SQLite check_same_thread=False para Flask threaded

## Patches Aplicados (autonomous_engine.py)
- FIX-FS, BYPASS-APPROVAL, CREATIVE-PLAN
- CREATIVE-BOOTSTRAP, CREATIVE-FEEDBACK v4 (used_by_tasks)
- FIX-VERIFY, FIX-PRIORITY, FIX-NOME-v5
- FIX-STRIP-v6, FIX-PLAN-v1

## Dependencias
- Python: requests, scrapling, flask, flask-cors, sqlite3
- APIs Cloud: Groq (qwen3.8-27b), Gemini (gemini-3.5-flash), NVIDIA (mistral-large)
- Local: llama.cpp (qwen2.5-0.5b.gguf, porta 8080)
- Hardware: Android Termux (4GB RAM) + PC Windows (GTX 1060 6GB)

## Problemas Conhecidos
1. Plugin correcao_autonoma desativado (import quebrado)
2. Conflito /search entre pesquisa e busca_avancada (resolvido auto)
3. Scrapling curl_cffi nao compila no Termux (usa requests+Selector)

## Repositorios
- GitHub: https://github.com/SilgorThyrin/Kael_ia
- Magnitude (Fase 2): https://github.com/magnitudedev/magnitude


## Modulo Geracao Dinamica (2026-12-14)
- Arquivo: core/gerador_dinamico.py (v5, standalone: re, requests, difflib)
- Rota: POST /gerar_codigo_llm {objetivo, linguagem} — /gerar_codigo (templates) segue intacto
- Fluxo: detectar linguagem -> prompt few-shot com regras -> cloud (fallback_manager.gerar_resposta_cloud, retorna str) -> validar -> se reprovar: local 0.5B (:8080 /v1/chat/completions) -> validar
- Validacao: sintaxe (chaves/self./def/end), semantica (move_and_slide, velocity.z, _input_process, part:Connect, hit.Part), anti-eco (difflib > 0.9 vs exemplo)
- Retorno: {"sucesso", "codigo", "linguagem", "modo": "dinamico", "origem": "cloud|local"}

## 📦 NOVOS_MODULOS_14DEZ

### Segurança
- `core/secrets_vault.py` — RSA-2048 (cofre)
- `plugins/plugin_seguranca.py` — GRIM local (`/scan_seguranca`)

### Validação de Código
- `core/code_critic.py` — validação estática GDScript/Luau
- `core/godot_pipeline.py` — pipeline Godot + Code Critic
- `core/roblox_pipeline.py` — pipeline Roblox + Code Critic

### Dashboards
- `routes/dashboard_routes.py` — SSE `/system_stats_stream`
- `ui/chat.html` — menu ⚙️ interativo

### Loop Autônomo
- `core/autonomous_engine.py` — patches: FIX-FS, BYPASS-APPROVAL, FIX-NOME-v5, FIX-STRIP-v6, FIX-VERIFY, FIX-PRIORITY, CREATIVE-PLAN, CREATIVE-BOOTSTRAP, CREATIVE-FEEDBACK v4 (used_by_tasks)

### Memória
- `core/memoria_sessao.py` — cross-turn
- `core/creativity_engine.py` — dedup + log de save
- `kael_knowledge/ideias_criativas.json` — runtime (não commitar)

### Fallback Cloud
- `core/fallback_manager.py` — `messages` array + `systemInstruction` (Gemini)

### Parse Resiliente (Bug B fix — 14/Dez)
- `_plan_task`: `_extrair_json_plano()` extrai JSON de fence/texto/quote-simples/trailing-comma
- Retry com prompt estrito se falhar; fallback final = 1 subtarefa = descrição
- `add_idea` + `_save_ideas`: dedup por `(genero, ideia)`; `used_by_tasks` rastreia por task_id
- `_save_ideas`: retorna OK/falha no log (não mais `except: pass`)

### Auditor de Segurança (15/Dez)
- `core/security_auditor.py` — audit de AST (`auditar_arquivo_python`), regex (`auditar_arquivo_python_regex`, `auditar_arquivo_regex`) e dependências (`auditar_dependencias`).
- `FALSOS_POSITIVOS_KAEL` — whitelist por arquivo/tipo (auto-referência de regras regex, loopback `localhost`/`127.0.0.1`, sanitização por `re.sub`).
- `eh_falso_positivo()` — filtro aplicado em `auditar_diretorio()`.
- Endpoint `/auditar_seguranca` (POST) em `api_server.py`.
- Resultado atual: **0 vulnerabilidades** em 116 arquivos.


### Verify-First (15/Dez)
- `core/verifier.py` — `verificar_codigo_sandbox(caminho, linguagem="auto")` → `{verified, checks, motivo, linguagem}`
- `autonomous_engine`: `_snapshot_code_files()` (mtime de .py/.gd/.lua/.luau/.cs), `_verificar_resultado(subtask, snap_antes)`
- Hook: antes de `_set_subtask_status(..., "completed")` — se `verified=False` → `needs_review` + `paused`


### Tool Guardrails + Failure Budget (15/Dez)
- `core/tool_guard.py` — `validar_subtask()` (10 padrões bloqueados + 5 paths proibidos + path traversal) e `parse_result()` (13 markers)
- `autonomous_engine`: pre-execution guard antes de `_set_subtask_status(running)`; failure budget no `_run_loop` (3 consecutivas → pause)


### Hybrid RAG (15/Dez)
- `core/hybrid_rag.py` — `_rrf_merge(listas, k=60)`, `_norm_fts5`, `_norm_vetorial`, `buscar_hibrido(query, top_k=10)`
- `kael_search.py` chama `buscar_hibrido` (fallback = RAG local puro)
- **FIX aplicado (15/Dez — commit 7ffb6e9)**: 4 imports/chamadas corrigidas
  - `RagScraper` → `RAGScraper`
  - `rag_scraper.search()` → `rag_scraper.buscar_contexto()`
  - `rag_scraper.index_document()` → `rag_scraper.rag.indexar_arquivo()`
- Hook Hybrid RAG **ATIVO**: `KaelSearch.search()` retorna `method=hybrid_rag`
