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
