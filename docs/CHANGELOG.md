# 📅 Kael IA — Changelog

## 🌐 Fase 11: Web Avançada com Obscura (2026-12-29)
- Nova ferramenta `raspar_web_avancado` no ToolCatalog para sites dinâmicos (JS).
- Integração com Obscura (Rust headless browser) via CDP, substituindo limitações de scrapers tradicionais.
- Wrapper leve (`core/obscura_scraper.py`) com gerenciamento automático de processo e fallback seguro.
- Sem dependências pesadas de navegador: usa o motor V8 embutido do Obscura.

## 🔧 Fase 10: GitHub + Skills (2026-12-29)
- ToolCatalog +3 ferramentas (agent/tools_github.py): git_sync (add+commit+push), github_api (buscar_repos/ler_arquivo/listar_releases), instalar_skill (clone publico -> SKILL.md obrigatorio -> auditor de seguranca -> skills/ + registro no chat)
- Token GitHub: gh auth token (fresco, renovado) -> SecretsVault (fallback); gh na allowlist
- Skill de terceiros so instala se passar no security_auditor (critico/alto bloqueiam)
- 10 testes novos (tests/test_github_tools.py), rede mockada — suite 353 OK (1 skip)

## ⚡ Fase 9.1: Modelo leve no PC (2026-12-29)
- Padrão local: Qwen3-4B-Instruct-2507 Q4_K_M (2,3 GB) com -ngl 99 e ctx 6144 → ~2 GB de VRAM livre
- Qwen3-8B permanece sob demanda: garantir_motor(MODELO_PESADO) (perfil antigo -ngl 35 / ctx 4096)
- Wake-on-demand no agent/llm.py: o loop acorda o motor e registra atividade a cada chamada
- INICIAR_KAEL_PC.bat atualizado (4B, espera 8s); hibernação 5 min inalterada

## ✅ Fase 9: Agente Unificado (2026-12-29)
- Núcleo `agent/` (llm.py, tools.py, loop.py): loop Pensar→Agir→Observar com function calling nativo + fallback JSON
- Catálogo único de 9 ferramentas com tool_guard, raízes permitidas e allowlist sem shell
- /chat e /chat/stream integrados ao agente (progresso SSE em tempo real + cancelamento)
- Wrappers legados (react_loop, kael_executor, natural_language_executor) delegam ao núcleo
- Bugs corrigidos: tarefa de código em background, executar_tarefa_inteligente ausente (scheduler), camada NL que devolvia dict como reply
- Limpeza: 27 scripts de patch + 6 backups removidos; .pyc fora do versionamento
- Testes: tests/test_agent_core.py (24 testes novos) + suíte legada restaurada (319)
- Recuperação: projeto completo restaurado do commit órfão 6f13b0c (merge 44b63b1)

Histórico de mudanças por data.

### Testes (15/Dez)
- **CI verde: 128 tests OK** (120 → 128)
- `test_context_compressor.py` reescrito para API atual (`comprimir_historico` + `estatisticas_compressao`) — 7 casos
- `test_skill_manager.py` reescrito para API atual (`adicionar/remover/buscar_relevantes/listar`) — 6 casos
- Removido `corrigir_imports.py` (script obsoleto)

### Segurança (15/Dez)
- **`core/security_auditor.py`**: auditor de segurança interno (AST + regex + deps).
- **FALSOS_POSITIVOS_KAEL**: whitelist com 12 arquivos e tipos documentados (auto-referência de regras, loopback, sanitização).
- **`eh_falso_positivo()`** filtra em `auditar_diretorio()`.
- **Fixes**: `reasoning.py` (parâmetro SQL), `sandbox_executor.py` (sem f-string), `autonomous_engine.py` (DDL sem f-string).
- **Auditoria final**: 23 → **0 vulnerabilidades** (116 arquivos).
- **222 tests OK** (zero regressão).

## 14/Dez/2026

### Fixes
- **CREATIVE-FEEDBACK v3**: falha de infra (parse/timeout) não julga ideia criativa. Só marca `sucesso=True/False` quando a task criativa **realmente executou** (`n_exec > 0`).
- **add_idea** agora deduplica (não cria 3x a mesma ideia).
- `_save_ideas` agora loga OK/falha (antes era `except: pass`).
- Restaurados patches `FIX-FS`, `BYPASS-APPROVAL`, `FIX-NOME-v5`, `FIX-STRIP-v6`, `FIX-VERIFY`, `CREATIVE-PLAN`, `CREATIVE-BOOTSTRAP`, `CREATIVE-FEEDBACK` no `autonomous_engine.py` (do commit `2590d51`, corrigida indentação do REFLEXION).

### Chore
- `ideias_criativas.json` removido do tracking (é runtime). Adicionado ao `.gitignore`.
- Cache poluído de ideias resetado (`sucesso=True` → `None`).

### Refinamentos (mesma data)
- **CREATIVE-FEEDBACK v4**: só marca ideias usadas via `used_by_tasks` (não mais todas do gênero).
- **add_idea**: campo `task_id` + `used_by_tasks` (lista). `sucesso` preservado se `None`.
- **_save_ideas**: dedup por `(genero, ideia)` em vez de `timestamp` (corrigiu 9→18 duplicação).
- **Bug B (parse resiliente)**: `_plan_task` aceita fence em qualquer posição, texto antes/depois, single-quote, trailing comma. Retry com prompt estrito se falhar. Fallback: 1 subtarefa = descrição.
- **REFLEXION**: `tarefa` → `description` (era NameError silencioso).
- **import re** no `autonomous_engine.py` (linha 31).

## 13/Dez/2026

### Features
- **Dashboard SSE** (`/system_stats_stream`) via Blueprint em `dashboard_routes.py` — CPU, RAM, Motor 8080 em tempo real.
- **Menu interativo** ⚙️ no `chat.html`.
- **GRIM** integrado (`plugin_seguranca.py`, `/scan_seguranca`) — filtra falsos positivos de webshell.
- **Secrets Vault** (`core/secrets_vault.py`) — RSA-2048.
- **Code Critic** (`core/code_critic.py`) — validação estática GDScript/Luau.
- **Roblox Pipeline** (`core/roblox_pipeline.py`) + **Godot Pipeline** atualizado com Code Critic.

### Fixes
- `pkg install python-cryptography` (nativo) resolveu o `cryptography` incompatível com Termux.

## 12/Dez/2026

### Fixes (sessão longa)
- **Memória cross-turn**: `core/memoria_sessao.py` plugado no `/chat` (write + read).
- **Fallback preserva persona + histórico**: `fallback_manager` aceita `messages` array e usa `systemInstruction` no Gemini.
- `/chat/status` sem 500 — `_KAEL_ULTIMO_AVISO_TRAVA` declarado.
- `/tarefa` funcional (dispatcher genérico inserido antes do `_int_apps`).
- **P0.2**: `_plan_task` usa cloud (Gemini/Groq) em vez do Qwen 0.5B local.
- **P0.3**: `creative_generate` escolhe por score (diversidade + tamanho).
- **P0.4**: `get_ideas_for_genre` prioriza `sucesso=True`.

### Docs
- Roadmap atualizado com Strix, GRIM, Code Council, awesome-gamedev-skills.
- `STATUS_ATUAL.md` inicial.

## Histórico anterior
Ver `git log --oneline -30`.

### Fix regressão + #5 (15/Dez)
- Restaura classe ContextCompressor sobrescrita por engano; funde com funções LLMSlim (coexistem)
- test_context_compressor_class.py recuperado → 131 tests OK (era 128)
- Boot sem AVISO de compressor (confirmado no Termux)
- #5 Skills dinâmicas concluído (store + endpoints + injeção no chat)

### Manutenção (15/Dez)
- fix Groq: modelos mortos → válidos (gpt-oss-120b/20b)
- fix SecretsVault: obter_secret/salvar_secret (resolve erro de boot do pesquisa_brave)
- test_secrets_vault.py (round-trip + default), guardado por cryptography
- Boot limpo; suíte 133 OK

### #6 RAG por chunks (15/Dez)
- core/rag_chunks.py: chunking por função/bloco (.py/.gd/.lua) + RAGChunks(RAGLocal) aditivo
- buscar_chunks: prefix match + sanitização + bm25 → arquivo:símbolo:linhas
- Endpoints /rag/indexar, /rag/buscar; 7 testes; suíte 140 OK
- Prova: Ecos_de_Aethelgard 13 chunks; "montar" → MountService:Montar 106-138

### #11 Planejador multi-passo (15/Dez)
- core/planner_multistep.py: decompor→gerar→validar cada subtarefa, consolidar código final
- Endpoint /gerar_codigo_planejado
- 5 testes; suíte 145 OK

### #13 Gerador de Testes (15/Dez)
- `core/gerador_testes.py`: AST extraction + LLM test generation + sandbox execution
- Hook pós-geração: testes automáticos para Python nota ≥ 8
- Endpoint `/gerar_testes`
- 6 testes unitários; suíte 159 OK

### #14 Refatorador Inteligente (15/Dez)
- `core/refatorador.py`: AST-based code smell detection + LLM refactoring + test validation
- Endpoints `/refatorar/analise` e `/refatorar`
- 7 testes; suíte 166 OK

### #12 Memórias de Aprendizado (15/Dez)
- `core/memorias_aprendizado.py`: cache inteligente de soluções nota ≥ 8
- Hooks no gerador: reutiliza soluções similares, economiza API cloud
- Endpoints `/aprendizado/*`
- 8 testes; suíte 159 OK

### #16 Revisão Multi-Especialista (15/Dez)
- `core/revisor_multi.py`: 3 especialistas (segurança/performance/legibilidade) + nota ponderada + plano de ação
- Endpoints `/revisar` e `/revisar/refatorar`
- 4 testes; suíte 170 OK

### #15 Documentação Automática (15/Dez)
- `core/gerador_docs.py`: docstrings PEP 257, README, diagramas Mermaid
- Endpoints `/documentar/docstring` e `/documentar/projeto`
- 5 testes; suíte 175 OK

### #17 Integração Git Inteligente (15/Dez)
- `core/git_manager.py`: commits convencionais automáticos, branches feature, descrição de PR
- Endpoints `/git/commit`, `/git/branch`, `/git/pr`
- 4 testes; suíte 179 OK

### #18 Agendador de Tarefas Longas (15/Dez) - FINAL DO ROADMAP TERMUX
- `core/task_scheduler.py`: fila persistente, worker em background, pause/resume/cancel, notificações
- Endpoints `/tarefas/agendar`, `/tarefas/listar`, `/tarefas/<acao>`
- 4 testes; suíte 183 OK
- **ROADMAP TERMUX (#1-#18) 100% CONCLUÍDO** 🎉

### Fase 6: Auditoria e Otimização (15/Dez)
- Adicionados #19 (Auditor Segurança), #20 (Otimizador Dispositivo), #21 (Revisor UI/UX Visão), #22 (Agente CI/CD).
- Iniciando implementação do #19.

### #19 Auditor de Segurança (15/Dez)
- `core/security_auditor.py`: detecção de vulnerabilidades via AST/Regex (exec/eval, hardcode secrets)
- Endpoint `/auditar_seguranca`
- 4 testes; suíte 187 OK

### #20 Otimizador de Dispositivo (15/Dez)
- `core/device_optimizer.py`: análise de storage, processos órfãos e limpeza de caches
- Endpoints `/otimizar_dispositivo/analise` e `/otimizar_dispositivo/executar`
- 4 testes; suíte 191 OK

### #21 Revisor de UI/UX com Visão (15/Dez)
- `core/ui_vision_reviewer.py`: análise de screenshots (resolução, proporção) + geração de prompt de correção
- Endpoint `/revisar_ui`
- 4 testes; suíte 195 OK

### #22 Agente de CI/CD e Release (15/Dez) - FINAL DA FASE 6
- `core/ci_cd_agent.py`: status git, pré-commit checks (testes), geração de changelog e tagging de release
- Endpoints `/ci_cd/status`, `/ci_cd/pre_commit`, `/ci_cd/release`
- 5 testes; suíte 200 OK
- **FASE 6 100% CONCLUÍDA** 🎉

### Fase 7: Skills de Elite (16/Dez)
- Adicionados #23 (Código Mínimo), #24 (Design Visão LLM), #25 (Segurança Pro), #26 (Pipeline Engenheiro).
- Iniciando #25.

### #25 Auditor de Segurança Pro (16/Dez)
- +7 regras regex Python + verificador de dependências CVE offline
- 10 testes; suíte 206 OK

### #23 Código Mínimo (16/Dez)
- `detectar_minimalismo()` + `refatorar_minimalista()` no refatorador
- 6 novos testes; suíte 212 OK

### #24 Revisor de Design (16/Dez)
- `analisar_design_generico()` + `revisar_ui_completa()` no ui_vision_reviewer
- 6 novos testes; suíte 218 OK

### #26 Pipeline Engenheiro Sênior (16/Dez) - FINAL DA FASE 7
- `core/pipeline_engenheiro.py`: orquestra segurança (#25) + minimalismo (#23) + refatoração (#14) + revisão (#16) + testes (#13)
- Endpoint `/pipeline_engenheiro`
- 4 testes; suíte 222 OK
- **FASE 7 100% CONCLUÍDA** 🎉

### Verify-First (15/Dez)
- **`core/verifier.py`**: verificação independente sem LLM (`verificar_codigo_sandbox`)
  - checa existência, conteúdo ≥10 chars, sintaxe (Python via ast, GDScript/Luau via code_critic)
- **`autonomous_engine.py`**: `_snapshot_code_files()` + `_verificar_resultado()` + hook no `_run_loop`
- Falha de verificação → subtarefa `needs_review` + task `paused` (não mais `completed` silencioso)
- **6 tests novos** em `tests/test_verifier.py`
- **228 tests OK** (222 → 228)

### Tool Guardrails + Failure Budget (15/Dez)
- **`core/tool_guard.py`**: `validar_subtask()` (bloqueia rm -rf, sudo, /system/, .., format, diskpart, chmod 777) + `parse_result()` (diferencia falha retryable de negada/vague_success)
- **`autonomous_engine.py`**: pre-execution guard + failure budget (3 falhas consecutivas → pause; negada → pause imediato)
- **8 tests novos** em `tests/test_tool_guard.py`
- Mock do `test_autonomous_engine` ajustado (`"ok"` → `"Diretório criado com sucesso"` — `parse_result` corretamente flagra respostas <15 chars como vague_success)
- **236 tests OK** (228 → 236)

### Hybrid RAG (15/Dez)
- **`core/hybrid_rag.py`**: `buscar_hibrido(query, top_k)` funde FTS5 (`rag_local`) + TF-IDF (`memoria_vetorial`) via RRF (k=60)
- Hook em `kael_search.py` (fallback = RAG local puro) — **nota: kael_search tem import quebrado pré-existente**
- **9 tests** em `tests/test_hybrid_rag.py`
- **245 tests OK** (236 → 245)

### Fix kael_search (15/Dez)
- **`core/kael_search.py`**: 4 fixes pré-existentes
  - `RagScraper` → `RAGScraper` (rename do refactor)
  - `rag_scraper.search()` → `rag_scraper.buscar_contexto()` (método real)
  - `rag_scraper.index_document()` → `rag_scraper.rag.indexar_arquivo()` (delegar ao RAGLocal)
- **Hook Hybrid RAG agora ATIVO** (não era dead code)
- Import `from core.kael_search import KaelSearch` funcional
- **245 tests OK**

### #3.1 Consolidação de Memória (17/Dez)
- `core/consolidar_memoria.py`: agrupamento Jaccard + decay exponencial + sumarização LLM + filtro eficácia
- Endpoint `/memoria/consolidar`
- 13 testes; suíte 258 OK

### #5 Reflexion Medido + Handoff (17/Dez)
- `core/reflexion_medido.py`: tracking eficácia + poda automática + handoff de contexto
- 4 endpoints /reflexion/*
- 12 testes; suíte 270 OK

### #32 Pentest Ativo (17/Dez)
- `core/pentest_ativo.py`: 30 payloads + teste de 10 endpoints + relatório de vulnerabilidades
- Endpoint `/pentest/executar`
- 14 testes; suíte 284 OK

### #31 Painel de Clientes Simulados (17/Dez)
- `core/clientes_simulados.py`: 5 personas com critérios e pesos específicos
- Endpoint `/clientes_simulados/avaliar`
- 14 testes; suíte 298 OK

### #30 Registry de Agentes Nomeados (17/Dez) - FINAL DA FASE 8
- `core/agent_registry.py`: 10 agentes (Arquiteto, Construtor, Pesquisador, Criador, Operador, Memória, Crítico, Evoluter, Guardião, Cliente)
- Mapeamento intenção→agente via keywords flexíveis + score
- Endpoints `/agentes/listar` e `/agentes/mapear`
- 14 testes; suíte 312 OK
- **FASE 8 100% CONCLUÍDA** 🎉

### Correção XSS (17/Dez)
- `core/pre_filtro_sensivel.py`: decorator `@filtro_xss` + função `filtrar_xss`
- Aplicado em 21 endpoints (20 via decorator + 1 manual no /chat)
- Pentest: 100% de bloqueio (50/50 payloads XSS)

### Expansão de Segurança (17/Dez)
- `core/pre_filtro_sensivel.py`: novos padrões SQLi, Path Traversal, Cmd Injection
- Pentest geral: 66.7% de bloqueio (melhoria de 36.7pp)

### #3.2 Auto-avaliação de Qualidade (17/Dez)
- `core/auto_avaliacao.py`: avaliação heurística de código e estrutura de projeto
- Endpoints `/avaliacao/codigo` e `/avaliacao/projeto`
- 7 testes; suíte 319 OK

### Melhoria de Wake-up Automático (17/Dez)
- Fim da necessidade de intervenção manual no Termux para "acordar" o Kael
- Inicialização robusta do `llama-server` com cleanup de processos e health check
- Logs visíveis no console: "Detectada atividade", "Iniciando llama-server", "Motor pronto em Xs"

### #35 Shim OpenAI-Compat + UI Web (17/Dez)
- `core/openai_compat.py`: blueprint OpenAI-compat com HTTP interno (sem import circular)
- `static/index.html`: UI web leve estilo ChatGPT
- Endpoints: `/v1/models`, `/v1/chat/completions` (stream + JSON), `/v1/completions`
- Suíte: 319 testes OK

### Auditoria de Regressão (18/Dez)
- Corrigidos 3 endpoints quebrados (HTTP 500 → 200)
- Decorator `@filtro_xss` agora apenas rejeita entrada maliciosa
- SQLite thread-safe para Flask `threaded=True`
- Validação de código via `validador_codigo` (não método inexistente)

### Segurança 100% (18/Dez)
- `core/pre_filtro_sensivel.py`: +13 padrões SSRF + +17 padrões RCE
- Taxa de bloqueio: 66.7% → **100%** (300/300 payloads)
