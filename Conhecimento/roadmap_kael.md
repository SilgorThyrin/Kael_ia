# ROADMAP KAEL IA
**Ultima atualizacao:** 14/Dez/2026

## Fase 1: Fundacao (COMPLETA)
- [x] sqlite-vec (memoria vetorial)
- [x] LLMSlim (compressao de contexto)
- [x] Scrapling + RAG local (FTS5)
- [x] Mixture of Agents (Groq/Gemini/NVIDIA)
- [x] APIs publicas (clima, financas, jogos, SO)
- [x] Pipelines Godot/Roblox (3 templates cada)
- [x] Endpoints /gerar_codigo e /pesquisa
- [x] Persistencia distribuida (fcntl.flock + merge)
- [x] Creative Feedback v3
- [x] 10 patches no autonomous_engine.py

## Fase 2: Inteligencia Godot/Roblox (EM ANDAMENTO)
- [x] RAG local adaptado para SQLite FTS5 no Termux
- [ ] Godot-Python Bridge para testes automaticos
- [ ] Magnitude Engine (magnitudedev/magnitude)
  - Motor Rust GPU->RAM->SSD
  - Roda Qwen3-30B-A3B (MoE) na GTX 1060 6GB
  - API OpenAI-compativel
  - NAO roda no Termux
- [ ] Backend Magnitude no kael_executor.py
- [ ] Mais templates Godot (plataforma 2D, inventario, IA)
- [ ] Geracao via LLM alem dos templates

## Fase 3: Arquitetura Distribuida
- [ ] Tunel WebSocket seguro (Mobile <-> PC)
- [ ] Delegacao de tarefas pesadas ao PC
- [ ] Sincronizacao de memoria entre dispositivos

## Fase 4: Monitoramento e Otimizacao
- [ ] Telemetria pynvml no CustomTkinter
- [ ] Perfilagem de memoria com Scalene
- [ ] Auto-avaliacao de qualidade (meta: 8/10)
- [ ] Rollback inteligente via difflib

## Metricas Atuais
- Commits: 8c4f185
- Modulos core: 40+
- Endpoints API: 3
- Templates codigo: 6 (3 Godot + 3 Roblox)
- APIs cloud: 3 (Groq, Gemini, NVIDIA)
- Ideias criativas: 15 (12 marcadas sucesso=True)


## Atualizacao 2026-12-14 - Fase 2
- [x] Item 2: Geracao dinamica via LLM - rota /gerar_codigo_llm, cloud-first + validador + anti-eco (commits 4da3523, 281d2c0, 584272f)
- [ ] Item 1: Godot-Python Bridge (testes automaticos) <- PROXIMO
- [ ] Item 3: Magnitude Engine (PC Windows / GTX 1060)
- [ ] Item 4: Novos templates (plataforma 2D, inventario, IA de inimigos)
Licao: 0.5B local nao sustenta geracao de codigo (eco do exemplo + APIs inventadas). Codigo = cloud-first; validacao estatica nao substitui execucao real (papel do Bridge).

## 📈 PROGRESSO_14DEZ
- ✅ Fase 1 completa
- ✅ Fase 2 item 2: geração dinâmica via LLM (`/gerar_codigo_llm`)
- ✅ Creative Feedback v4 (marca só as ideias usadas via `used_by_tasks`)
- ✅ Dashboard SSE + menu ⚙️ (Fase 4 parcial)
- ✅ GRIM local + RSA Vault
- ✅ Memory cross-turn
- ✅ Bug B: parse resiliente no _plan_task (fence + retry + fallback)
- ✅ _save_ideas dedup por texto (9→18 corrigido)
- ⏳ Fase 2 item 1: Godot-Python Bridge
- ⏳ Fase 2 item 3: Magnitude Engine no PC
- ⏳ Fase 2 item 4: Novos templates (plataforma 2D, inventário, IA)
- ⏳ Fase 3: WebSocket Mobile↔PC
- ⏳ Fase 4: Telemetria pynvml, Scalene

Ver `docs/STATUS_ATUAL.md`, `docs/CHANGELOG.md`, `docs/MAINTENANCE.md`.

## Atualizacao 2026-12-15 - CLI-Anything integrado
- [x] CLI-Hub instalado no Termux (cli-anything-hub 0.4.1)
- [x] Harness Godot instalado (cli-anything-godot 1.0.0)
- [x] Wrapper seguro: core/cli_tools.py (subprocess + allowlist)
- [x] Gerador de CLIs próprios: core/cli_generator.py (usa /gerar_codigo_llm cloud-first)
- [x] Primeiro CLI gerado: kael-pesquisa (consulta /pesquisa)
- [ ] Endpoint /gerar_cli <- PROXIMO
- [ ] Integrar execução real via túnel WebSocket Mobile↔PC (Fase 3)

## Fase 2 - Melhorias Prioritárias (2026-12-15)
### Alta Prioridade (Termux agora)
- [x] **#1 Reativar Plugin Correção Autônoma** ✅ — debug do import quebrado, Kael corrige erros sozinho
- [x] **#2 Memória Vetorial (TF-IDF + FTS5)** ✅ — busca semântica real, memória de longo prazo inteligente
- [x] **#3 Compressão de Contexto (LLMSlim)** ✅ — reduz tokens 40-60%, economiza API cloud
- [x] **#4 Dashboard de Métricas (CustomTkinter)** ✅ — CustomTkinter + gráficos (uso API, latência, qualidade código)

### Média Prioridade
- [x] **#5 Sistema de Skills Expandido** ✅ — Kael aprende novas capacidades dinamicamente
- [x] **#6 RAG Local Aprimorado (chunks por função/bloco)** ✅ — embeddings locais para busca mais precisa
- [x] **#7 Loop Autônomo com Avaliação de Qualidade (Nota 0-10)** ✅ — nota 0-10, decide se continua ou para

### Baixa Prioridade (precisa PC ou mais tempo)
- [ ] **#8 Godot-Python Bridge** — valida GDScript no Godot headless (PC Windows)
- [ ] **#9 Túnel WebSocket Mobile↔PC** — delega tarefas pesadas ao PC (GTX 1060)
- [ ] **#10 Telemetria + Otimização (Scalene)** — identifica gargalos de performance

### Ordem de Execução Sugerida
1. #1 Correção Autônoma (baixo esforço, alto impacto)
2. #2 sqlite-vec (média complexidade, autonomia real)
3. #3 LLMSlim (economia de tokens = menos custo cloud)
4. #4 Dashboard (visualização do progresso)
5. #5-7 Skills/RAG/Qualidade (refinamento)
6. #8-10 PC/Distribuído (quando sincronizar com Windows)

### Lições Aprendidas
- 0.5B local não sustenta geração de código (eco do exemplo + APIs inventadas)
- Codigo = cloud-first (Groq→Gemini→NVIDIA), local 0.5B = fallback
- Validação estática (AST/regex) não substitui execução real (papel do Bridge)
- Loop de feedback real (3 tentativas) corrige erros de runtime automaticamente

## 🧪 CI (15/Dez)
- 128 tests OK (commit `1d2bc70`)

## 🔧 Manutenção (15/Dez)
- Groq modelos válidos; SecretsVault.obter_secret/salvar_secret; pesquisa_brave carrega; boot limpo; 133 tests OK

## Fase 5 — Novas Melhorias #11–#18 (2026-12-15)
### Novas
- [x] **#11 Loop Autônomo com Planejamento Multi-Passo** ✅ — decompõe objetivo em subtarefas ordenadas; gera+valida cada uma; integra código final (core/planner_multistep.py)
- [x] **#12 Memórias de Aprendizado** ✅ — salva {objetivo, código, nota>=8} p/ reutilizar em objetivos similares (estende #2)
- [x] **#13 Gerador de Testes Automáticos** ✅ — gera testes unitários do código gerado e roda até passar
- [x] **#14 Refatorador Inteligente** ✅ — detecta duplicação/funções longas/complexidade e refatora mantendo testes
- [x] **#15 Documentação Automática** ✅ — docstrings/README/diagramas Mermaid gerados e atualizados
- [x] **#17 Integração Git Inteligente** ✅ — commits/branches/PRs automáticos com mensagens descritivas
### Extensões (aprimoram existente, não duplicam)
- [x] **#16 Revisão Multi-Especialista** ✅ — segurança/perf/legibilidade por modelos distintos, consolidado (aprimora #7)
- [x] **#18 Agendador de Tarefas Longas** ✅ — background + notificações + pause/resume (aprimora autonomous)
### Ordem sugerida
#11 → #12 → #13 (top-3) → #14 → #16 → #15 → #17 → #18
### Duplicatas checadas (15/Dez)
- Revisão Multi-Modelo ≠ #7 (avaliador único) → #16 extensão
- Executor Background já existia parcialmente → #18 extensão
- Planejamento #11 ≠ _plan_task (agente NL) → novo (decomposição de código)

## Fase 6: Auditoria e Otimização Avançada (NOVA)
### Alta Prioridade (Impacto direto em segurança e estabilidade)
- [x] **#19 Auditor de Segurança e Dependências** ✅ — varredura de vulnerabilidades (AST + Regex), detecção de código inseguro (ex: eval, hardcode) e sugestão de patches.
- [ ] **#20 Otimizador de Dispositivo/Sistema** — análise de RAM/CPU/Storage no Termux, limpeza de cache e gerenciamento de processos órfãos do Kael.
### Média/Baixa Prioridade (Recursos avançados)
- [x] **#21 Revisor de UI/UX com Visão** ✅ — análise de screenshots via `kael_vision.py` cruzada com RAG de chunks para sugerir melhorias de interface no código.
- [ ] **#22 Agente de CI/CD e Release** — hook de pré-commit, geração automática de CHANGELOG, tagging e validação de qualidade antes do push.
### Ordem de Execução
#19 (Segurança do Projeto) → #20 (Estabilidade do Termux) → #22 (Automação) → #21 (Visão Computacional)

## Fase 7: Skills de Elite (2026-12-16)
### Extensões (melhoram módulos existentes, sem duplicar)
- [x] **#25 Auditor de Segurança Pro (Cloudflare-style)** ✅
- [x] **#23 Princípio de Código Mínimo (Ponytail-style)** ✅
- [x] **#24 Revisor de Design com Visão LLM (Impeccable + Hallmark)** ✅
### Orquestração
- [x] **#26 Pipeline Engenheiro Sênior (Matt Pocock)** ✅
### Ordem de Execução
#25 (segurança, alto impacto) → #23 (minimalismo) → #24 (visão LLM) → #26 (orquestrador)
### Duplicatas checadas (16/Dez)
- #25 ≠ #19 (adiciona regras + deps) | #23 ≠ #14 (adiciona minimalismo) | #24 ≠ #21 (adiciona visão LLM real) | #26 = orquestrador dos existentes


## 🛡️ SEGURANÇA — 15/Dez/2026
- ✅ `core/security_auditor.py`: auditor interno (AST + regex + dependências)
- ✅ Whitelist `FALSOS_POSITIVOS_KAEL` (auto-referência, loopback, sanitização)
- ✅ **0 vulnerabilidades** em 116 arquivos do `core/` (era 23)
- ✅ 4 fixes SQL/DDL (sem f-string)
- ✅ **222 tests OK**

Próximo: Fase 2 item 1 — Godot-Python Bridge

---

## 🚀 MELHORIAS AVANÇADAS (15/Dez/2026)

### 🥇 #1 Verify-First (EM IMPLEMENTAÇÃO)
- Novo `core/verifier.py` — verificação independente sem LLM (sintaxe Python/GDScript/Luau + conteúdo mínimo)
- Hook em `autonomous_engine._run_loop`: snapshot mtimes antes/depois da subtarefa
- Se falha → `needs_review` + task pausa; se OK → `completed`
- `_result_failed` (keyword-matching) passa a ser complementar, não autoridade
- [x] verifier.py criado
- [x] hook no _run_loop
- [x] 6 testes novos

### 🥈 #2 Tool Guardrails + Failure Budget (EM IMPLEMENTAÇÃO)
- Retorno estruturado das tools: `{ok, erro, hint, retryable}`
- `core/tool_guard.py` — validação pre-tool-call (schema/tipos/paths)
- Failure budget: 3 falhas consecutivas → pausa + needs_review
- [x] padronizar retorno de tools (parse_result)
- [x] tool_guard.py
- [x] hook no _run_loop (guard + budget)

### 🥉 #3 Hybrid RAG (CONCLUÍDO — consolidação em #3.1)
- `core/hybrid_rag.py` — FTS5 + TF-IDF fundidos (RRF, k=60)
- Metadata boost (projeto, data, tipo)
- `consolidar_memoria()` periódica (agrupa, sumariza cloud, decay)
- [x] hybrid_rag.py (FTS5 + TF-IDF via RRF k=60)
- [x] hook em kael_search.py (fallback = RAG local puro)
- [ ] consolidar_memoria.py → movido para **#3.1** (requer decisões de design: agrupar, sumarizar, decay, storage)

### #4 MCP Client Local
- `core/mcp_client.py` — stdio MCP servers (config/mcp.json)
- `tools/list` → registry; `tools/call` → execute
- Aprovação por ferramenta via permission_policy
- [ ] mcp_client.py
- [ ] integração registry
- [ ] 3 MCP servers testados

### #5 Reflexion Medido + Handoff
- Lição com métrica: `{id, vezes_aplicada, vezes_sucesso, eficacia}`
- Poda automática (eficacia < 30% após 5 usos → remove)
- Handoff: context_compressor detecta >80% janela → sumariza + reinicia sessão
- [ ] tracking em reflexion_loop
- [ ] handoff no context_compressor

### Upgrades em módulos existentes
- `_result_failed` (keywords) → retorno estruturado (via #2)
- `reflexion_loop` → tracking de eficácia (via #5)
- `rag_local` (FTS5) → hybrid RAG (via #3)
- `context_compressor` → handoff (via #5)
- `skill_manager` → bridge para MCP (via #4)
- `code_critic` → base do Verify-First (via #1)
- `fallback_manager` → classificação transient vs hard para retry
