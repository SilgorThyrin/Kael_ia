# ROADMAP KAEL IA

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
**Última atualização:** 17/Dez/2026 | **Commit:** `55c3bd7`

## 📊 Métricas Atuais
| Métrica | Valor |
|---|---|
| Módulos `core/` | 130 |
| Testes passando | 245 OK |
| Endpoints API | 42 |
| Vulnerabilidades | 0 (em 116 arquivos) |
| Commits | 55c3bd7 |

---

## ✅ Fase 1: Fundação (COMPLETA)
- [x] sqlite-vec (memória vetorial)
- [x] LLMSlim (compressão de contexto)
- [x] Scrapling + RAG local (FTS5)
- [x] Mixture of Agents (Groq/Gemini/NVIDIA)
- [x] APIs públicas (clima, finanças, jogos, SO)
- [x] Pipelines Godot/Roblox (3 templates cada)
- [x] Endpoints /gerar_codigo e /pesquisa
- [x] Persistência distribuída (fcntl.flock + merge)
- [x] Creative Feedback v4
- [x] 10 patches no autonomous_engine.py

## ✅ Fase 2: Inteligência Godot/Roblox (PARCIAL — 4/6)
- [x] RAG local adaptado para SQLite FTS5 no Termux
- [x] Geração dinâmica via LLM (`/gerar_codigo_llm`, cloud-first)
- [x] CLI-Anything integrado (harness Godot 4.x)
- [x] Wrapper seguro `core/cli_tools.py` + gerador `core/cli_generator.py`
- [ ] Godot-Python Bridge para testes automáticos (precisa PC)
- [ ] Magnitude Engine (Qwen3-30B na GTX 1060, precisa PC)

## ✅ Fase 5: Melhorias Termux #1-#18 (COMPLETA)
- [x] #1 Correção Autônoma | #2 Memória Vetorial | #3 LLMSlim | #4 Dashboard
- [x] #5 Skills Dinâmicas | #6 RAG por Chunks | #7 Avaliação Qualidade
- [x] #11 Planejamento Multi-Passo | #12 Memórias de Aprendizado
- [x] #13 Gerador de Testes | #14 Refatorador | #15 Documentação Automática
- [x] #16 Revisão Multi-Especialista | #17 Git Inteligente | #18 Agendador

## ✅ Fase 6: Auditoria e Otimização (COMPLETA)
- [x] #19 Auditor de Segurança | #20 Otimizador de Dispositivo
- [x] #21 Revisor UI/UX Visão | #22 Agente CI/CD

## ✅ Fase 7: Skills de Elite (COMPLETA)
- [x] #23 Código Mínimo (Ponytail) | #24 Revisor Design (Impeccable+Hallmark)
- [x] #25 Auditor Pro (Cloudflare) | #26 Pipeline Engenheiro (Matt Pocock)

## ✅ Melhorias Avançadas #27-#29 (COMPLETA)
- [x] #27 Verify-First (`core/verifier.py`)
- [x] #28 Tool Guardrails + Failure Budget (`core/tool_guard.py`)
- [x] #29 Hybrid RAG (`core/hybrid_rag.py`, RRF k=60)

---

## 🟡 Fase 3: Arquitetura Distribuída (precisa PC)
- [ ] Túnel WebSocket seguro (Mobile ↔ PC)
- [ ] Delegação de tarefas pesadas ao PC
- [ ] Sincronização de memória entre dispositivos

## 🟡 Fase 4: Monitoramento e Otimização (parcial)
- [x] Dashboard SSE + menu ⚙️ (CustomTkinter)
- [ ] Telemetria pynvml no PC
- [ ] Perfilagem de memória com Scalene
- [ ] Auto-avaliação de qualidade (meta: 8/10)
- [ ] Rollback inteligente via difflib

---

## 🎯 Próximos Passos (Termux)

### Alta Prioridade
- [x] **#3.1 Consolidação de Memória** ✅ — agrupa memórias similares, sumariza via LLM, aplica decay temporal
- [x] **#5 Reflexion Medido + Handoff** ✅

### Média Prioridade
- [ ] **#4 MCP Client Local** — stdio MCP servers (config/mcp.json) + registry de tools

### Baixa Prioridade (precisa PC)
- [ ] Godot-Python Bridge
- [ ] Magnitude Engine
- [ ] WebSocket Mobile↔PC

---

## 📚 Lições Aprendidas
- 0.5B local não sustenta geração de código (eco + APIs inventadas) → cloud-first
- Validação estática (AST/regex) não substitui execução real (papel do Bridge)
- Loop de feedback real (3 tentativas) corrige erros de runtime automaticamente
- SQLite+FTS5/TF-IDF é proposital para economizar RAM no Termux (não copiar FAISS/Chroma)

## Fase 8: Automejoria (2026-12-17) — inspirada no ULTRON
- [x] **#5 Reflexion Medido + Handoff** ✅
- [x] **#32 Pentest Ativo (Red Team)** ✅
- [x] **#31 Painel de Clientes Simulados** ✅
- [x] **#30 Registry de Agentes Nomeados** ✅
### Ordem
#5 → #32 → #31 → #30
