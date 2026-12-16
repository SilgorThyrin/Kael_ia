# ROADMAP KAEL IA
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
- [ ] **#5 Reflexion Medido + Handoff** — tracking de eficácia das lições + handoff quando contexto >80%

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
- [ ] **#5 Reflexion Medido + Handoff** — lições ganham {uso, sucesso, eficácia}; poda automática (eficácia <30% após 5 usos); handoff quando contexto >80% da janela (sumariza + reinicia sessão)
- [ ] **#32 Pentest Ativo (Red Team)** — testa os endpoints do Kael com payloads (XSS, SQLi, path traversal) e mede se tool_guard bloqueia
- [ ] **#31 Painel de Clientes Simulados** — personas de jogadores avaliam o jogo gerado (nota coletiva + feedback)
- [ ] **#30 Registry de Agentes Nomeados** — mapeia intenção→agente com roteamento explícito
### Ordem
#5 → #32 → #31 → #30
