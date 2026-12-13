# Roadmap do Kael

> Ultima atualizacao: 12/12/2026
> Arquitetura: VPS/Cloud 24/7 + APIs cloud (Groq/Gemini/NVIDIA) + Local (llama.cpp) como cofre de secrets.

---

## Fase 1 - Pensamento Previo, Memoria e Autonomia Confiavel (CONCLUIDA)

- Motor ReAct + Reflexion (core/reasoning.py) - Kael pensa, age, reflete e aprende.
- Tabela lessons no SQLite - licoes de erro persistidas e injetadas no prompt.
- Task Planner (core/task_planner.py) - decomposicao de tarefas com fallback seguro.
- Executor resiliente (core/natural_language_executor.py + core/kael_executor.py).
- Loop autonomo CLI (kael_autonomo.py) - planeja, executa, valida, aprende.
- CI/CD no GitHub Actions (kael_ci.yml) - compilacao + testes unitarios automaticos.

---

## Fase 2 - Servidor Cloud e APIs Pesadas (EM ANDAMENTO)

- Migrar Kael para VPS/Cloud (24/7, sem dependencia de PC local).
- task_planner.py delega planejamento complexo para APIs cloud (Groq/Gemini/NVIDIA).
- kael_executor.py usa APIs cloud para geracao de codigo (GDScript/Luau).
- Local (llama.cpp) atua APENAS como cofre: ler_secrets, validacao de chaves, arquivos sensiveis.
- Variaveis de ambiente: KAEL_API_URL, KAEL_MODEL_CLOUD para configurar endpoint cloud.
- Rotinas de manutencao: limpeza de caches/logs, backup automatico, diagnostico de integridade.
- [FUTURO] Magnitude Engine (magnitudedev/magnitude, 18.5k*): motor Rust que distribui modelos em tiers GPU->RAM->SSD. Roda Qwen3-30B-A3B (MoE) na GTX 1060 6GB via streaming de experts. API OpenAI-compativel (/v1/chat/completions) pluga direto no config_apis.json. Substitui llama.cpp no PC Windows, NAO roda no Termux.

---

## Fase 3 - Desenvolvimento de Jogos Autonomo (PROXIMA)

- Pipeline Godot: criar_cena, injetar_script_gdscript, validar_cena_headless.
- Pipeline Roblox: criar_script_luau, validar_luau_estatico, deploy_studio_bridge.
- Validacao cruzada: codigo gerado pela API cloud validado localmente antes de salvar.
- Auto-avaliacao de qualidade (meta: nota 8/10) com rollback inteligente via difflib.
- [FUTURO] Backend Magnitude no kael_executor.py: cadeia Groq -> Magnitude PC -> Gemini -> NVIDIA.

---

## Fase 4 - Monitoramento e Otimizacao (FUTURO)

- Telemetria pynvml (GPU) e psutil (CPU/RAM) no dashboard.
- Perfilagem de memoria com Scalene para detectar vazamentos.
- Compressao de contexto (LLMSlim) para reduzir custos de API cloud.
- Marketplace de plugins (comunidade).
