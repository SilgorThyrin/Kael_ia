# Roadmap do Kael
Ultima atualizacao: 13/12/2026
Arquitetura: VPS/Cloud 24/7 + APIs cloud (Groq/Gemini/NVIDIA) + Local (llama.cpp) como cofre de secrets.

## Fase 1 - Pensamento Previo, Memoria e Autonomia Confiavel (CONCLUIDA)
- Motor ReAct + Reflexion (core/reasoning.py) - Kael pensa, age, reflete e aprende.
- Tabela lessons no SQLite - licoes de erro persistidas e injetadas no prompt.
- Task Planner (core/task_planner.py) - decomposicao de tarefas com fallback seguro.
- Executor resiliente (core/natural_language_executor.py + core/kael_executor.py).
- Loop autonomo CLI (kael_autonomo.py) - planeja, executa, valida, aprende.
- CI/CD no GitHub Actions (kael_ci.yml) - compilacao + testes unitarios automaticos.

## Fase 2 - Servidor Cloud e APIs Pesadas (EM ANDAMENTO)
- Migrar Kael para VPS/Cloud (24/7, sem dependencia de PC local).
- task_planner.py delega planejamento complexo para APIs cloud (Groq/Gemini/NVIDIA).
- kael_executor.py usa APIs cloud para geracao de codigo (GDScript/Luau).
- Local (llama.cpp) atua APENAS como cofre: ler_secrets, validacao de chaves, arquivos sensiveis.
- Variaveis de ambiente: KAEL_API_URL, KAEL_MODEL_CLOUD para configurar endpoint cloud.
- Rotinas de manutencao: limpeza de caches/logs, backup automatico, diagnostico de integridade.
- [FUTURO] Magnitude Engine (magnitudedev/magnitude, 18.5k*): motor Rust que distribui modelos em tiers GPU->RAM->SSD. Roda Qwen3-30B-A3B (MoE) na GTX 1060 6GB via streaming de experts. API OpenAI-compativel (/v1/chat/completions) pluga direto no config_apis.json. Substitui llama.cpp no PC Windows, NAO roda no Termux.
- [NOVO] awesome-selfhosted-ai: Lista curada de 309 projetos open-source de IA para rodar localmente. Usar como fonte para futuras ferramentas (OCR, vetores, etc).

### 🔧 Ajustes Técnicos Críticos (Adicionados 13/12)
- **P0: Corrigir `registrar_acao` no Plugin de Correção Autônoma.** O plugin tenta importar `registrar_acao` de `core.kael_memory`, que provavelmente foi refatorado para `unified_memory.py` ou `memoria_longo_prazo.py`. O histórico de longo prazo fica cego sem essa correção.
- **Scrapling no Termux (Estratégia de Fallback).** Como o `curl_cffi` não compila no Android, a busca web via `requests` puro será bloqueada por TLS Fingerprint/Cloudflare. **Plano**: manter `requests` como fallback primário e delegar buscas web pesadas para o PC (Windows) via API local ou usar `curl` nativo do Termux via `subprocess`.
- **Mixture of Agents (Otimização de Rede).** Disparar 3 requisições HTTP paralelas (Groq + Gemini + NVIDIA) de um celular no 4G/5G consome banda e sofre com timeouts. **Plano**: implementar `ThreadPoolExecutor` com timeout agressivo (8s) e usar o resultado da API mais rápida.
- **Magnitude Engine (Expectativa de Performance).** O Qwen3-30B-A3B é MoE e roda na GTX 1060, mas a velocidade será de ~2 a 5 tokens/s devido ao offload. **Plano**: usar exclusivamente para `background tasks`.
- **Strix Integration (Segurança Autônoma).** Adicionar o Strix como plugin de pentest via API Cloud (`https://app.strix.ai/api/v1`), pois o Docker não roda no Termux.

## Fase 3 - Desenvolvimento de Jogos Autonomo (PROXIMA)
- Pipeline Godot: criar_cena, injetar_script_gdscript, validar_cena_headless.
- Pipeline Roblox: criar_script_luau, validar_luau_estatico, deploy_studio_bridge.
- Validacao cruzada: codigo gerado pela API cloud validado localmente antes de salvar.
- Auto-avaliacao de qualidade (meta: nota 8/10) com rollback inteligente via difflib.
- [FUTURO] Backend Magnitude no kael_executor.py: cadeia Groq -> Magnitude PC -> Gemini -> NVIDIA.
- [NOVO] awesome-gamedev-agent-skills: 79 skills para agentes de IA focadas em desenvolvimento de jogos (Godot, Roblox, Unity). Integrar ao `skill_manager.py`.
- [NOVO] mcpsh: Ponte Godot/Roblox via MCP. Permite que o Kael rode o Godot headless e corrija o código com base no erro real do motor.

### 🎮 Ajustes Técnicos de Pipeline (Adicionados 13/12)
- **Integração obrigatória do `code_critic.py`.** O fluxo deve ser: `Template Python` -> `LLM Customiza` -> `Code Critic (valida sintaxe GDScript/Luau)` -> `Salva`.
- **Segurança na Arquitetura Distribuída (Fase 3).** Comunicação celular (Termux) <-> PC (Windows) via WebSocket deve ser criptografada de ponta a ponta (RSA via `secrets_vault.py`).

## Fase 4 - Monitoramento e Otimizacao (FUTURO)
- Telemetria pynvml (GPU) e psutil (CPU/RAM) no dashboard.
- Perfilagem de memoria com Scalene para identificar gargalos no Termux.
- **Lazy Loading no `core/`.** Importação sob demanda (dentro das rotas) para os módulos mais pesados.
- **Dashboard em tempo real via SSE.** Expor as métricas de `resource_dashboard.py` via Server-Sent Events.
- [NOVO] GRIM (Segurança): Scanner de segurança local para agentes de IA. Roda nativamente no Termux (zero dependências de runtime) para achar chaves vazadas e rotas expostas.
- [NOVO] Code Council: Revisão de código multi-agente (LLMs "debatem" e um juiz consolida). Integrar ao fluxo de aprovação de código do Kael.
