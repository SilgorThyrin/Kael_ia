# Arquitetura do Kael AI

> Ultima atualizacao: 12/12/2026
> Arquitetura final: VPS/Cloud 24/7 + APIs cloud (Groq/Gemini/NVIDIA) + Local (llama.cpp) como cofre de secrets.

---

## 1. Visao Geral

O Kael e um agente de IA autonomo Privacy-First que roda em servidor cloud (VPS) 24/7.
A inferencia pesada e delegada a APIs cloud (Groq, Gemini, NVIDIA), enquanto o modelo
local (llama.cpp) atua EXCLUSIVAMENTE como cofre para dados sensiveis (chaves API, senhas, arquivos privados).

### Principios
- Privacy-First: Dados sensiveis NUNCA saem do ambiente local.
- Cofre Local: llama.cpp (porta 8080) processa apenas tarefas que envolvem secrets.
- APIs Cloud: Groq -> Gemini -> NVIDIA para planejamento, geracao de codigo e raciocinio complexo.
- Auto-Evolucao: Loop ReAct + Reflexion com aprendizado continuo via SQLite.

---

## 2. Fluxo de Dados

1. USUARIO -> api_server.py (Flask, porta 8000)
2. ROTEADOR -> Classifica intencao:
   - Sensivel (secrets/chaves) -> llama.cpp LOCAL (porta 8080)
   - Complexo (codigo/planejamento) -> API CLOUD (Groq/Gemini/NVIDIA)
3. EXECUTOR -> NaturalLanguageExecutor (loop ReAct):
   - Consulta licoes no SQLite (lessons)
   - Monta prompt estruturado
   - Despacha para kael_executor.py
4. FERRAMENTAS -> kael_executor.executar():
   - ler_secrets -> LOCAL (nunca envia para cloud)
   - gerar_codigo_godot -> API CLOUD
   - gerar_script_luau -> API CLOUD
   - ler/escrever_arquivo -> LOCAL
5. APRENDIZADO -> Se falha: ReasoningEngine.save_lesson()

---

## 3. Mapa de Diretorio

### Raiz (/)
- api_server.py: Servidor Flask (porta 8000)
- kael_app.py: Gerenciador de processos
- kael_autonomo.py: Loop autonomo CLI (ReAct + Planner)
- requirements.txt: Dependencias Python minimas

### Cerebro (/core)
- reasoning.py: Motor ReAct + Reflexion + banco de licoes
- task_planner.py: Decomposicao de tarefas com fallback
- natural_language_executor.py: Orquestrador do loop autonomo
- kael_executor.py: Dispatcher de ferramentas (local + cloud)
- kael_memory.py: Memoria persistente (SQLite)
- rag_local.py: RAG local com FTS5

### Plugins (/plugins/)
36+ plugins: Roblox Studio, Godot, clima, tradutor, backup, imagem, musica, etc.

### Scripts (/scripts/)
Validadores Luau, gerador de codigo, diagnostico, instalacao, manutencao.

### Interface (/android_assist/, /web/, /templates/)
APK Kotlin, dashboard web, chat HTML.

---

## 4. Regras de Seguranca

1. Nunca commitar secrets: .gitignore bloqueia config_apis.json, .env, *.db.
2. Cofre local: ler_secrets nunca envia dados para APIs cloud.
3. Sanitizacao: Prompts cloud passam por filtro de dados sensiveis.
4. Sandbox: Modificacoes automaticas validadas via py_compile antes de aplicar.
5. Dependencias leves: requirements.txt minimo, sem compilacao Rust no Android.

---

## 5. Configuracao Cloud

Variaveis de ambiente para o servidor VPS:
- KAEL_API_URL: endpoint cloud (ex: http://localhost:8000/v1/chat/completions)
- KAEL_MODEL_CLOUD: modelo Groq (ex: qwen/qwen3.8-27b)

Fallback chain: Groq -> Gemini -> NVIDIA -> llama.cpp local (apenas secrets).

### Motor local do PC (FUTURO - Fase 2)
Magnitude (magnitudedev/magnitude, Rust, Apache-2.0) substitui llama.cpp no PC:
- Distribui modelos em tiers: GPU VRAM -> RAM -> SSD NVMe
- Roda Qwen3-30B-A3B (MoE) na GTX 1060 6GB via streaming de experts
- API OpenAI-compativel em /v1/chat/completions
- Instalacao PC: https://magnitude.dev/download
- Entrada no config_apis.json:
  "magnitude_local_pc": {
    "base_url": "http://IP_DO_PC:PORTA/v1",
    "api_key": "local",
    "model": "qwen3-30b-a3b"
  }
- NAO roda no Termux (requer NVMe + binario Rust desktop)

---

## 6. Status das Fases

| Fase | Status | Descricao |
|------|--------|-----------|
| 1 | CONCLUIDA | ReAct + Reflexion + Task Planner + Executor resiliente |
| 2 | EM ANDAMENTO | Migracao VPS + APIs cloud + cofre local |
| 3 | PLANEJADA | Pipelines Godot/Roblox autonomos |
| 4 | FUTURO | Telemetria, LLMSlim, marketplace |

## Módulo de Segurança (Atualizado 13/12)
- `plugins/plugin_seguranca.py`: Integração com o GRIM (Grim-MCP). Executa auditoria local estática.
- Comando: `/scan_seguranca <caminho>`
- Filtro de Falsos Positivos: O plugin reconhece que o GRIM acusa arquivos `.py` locais como "webshells" (CWE-434) e resume o relatório para não poluir o chat.

## Fallback Web Scraper (Atualizado 13/12)
- `core/curl_fetcher.py`: Implementação de web scraping via `subprocess` chamando o `curl` nativo.
- Objetivo: Contornar bloqueios de TLS Fingerprint e Cloudflare que afetam o `requests` no Termux.
- Integração: Injetado automaticamente no `core/web_scraper.py` como segunda camada de tentativa.

## Code Critic (Atualizado 13/12)
- `core/code_critic.py`: Validador estático para GDScript e Luau.
- `core/godot_pipeline.py`: O pipeline do Godot agora chama o Code Critic antes de salvar. Se o LLM alucinar (ex: usar KinematicBody2D do Godot 3), o salvamento é bloqueado e o erro é retornado.

## Segurança Distribuída (Atualizado 13/12)
- `core/secrets_vault.py`: Implementação de criptografia RSA (2048 bits). Gera par de chaves na primeira execução.
- Objetivo: Criptografar payloads da comunicação WebSocket (Celular Termux <-> PC Windows) na Fase 3.

## Performance (Atualizado 13/12)
- Lazy Loading implementado no `api_server.py`. Os módulos pesados (orchestrator, scrapers) não são mais carregados no boot. Eles são importados sob demanda dentro das rotas, reduzindo o tempo de inicialização no Termux.

## Roblox Pipeline (Atualizado 13/12)
- `core/roblox_pipeline.py`: Pipeline de Luau com validação via Code Critic.
- Verifica balanceamento de 'do/end', 'function/end' e boas práticas de Workspace.
