# 🗺️ Mapa do Projeto Kael

> Gerado automaticamente em 11/12/2026 09:24
> Use este documento para verificação e manutenção do projeto.

---

## 📊 Visão Geral

| Métrica | Valor |
| :--- | :--- |
| Arquivos Python | 2866 |
| Arquivos Kotlin | 8 |
| APIs configuradas | 4 |
| Plugins | 36 |
| Skills | 11 |
| Core modules | 75 |

---

## 🐍 Backend Python

### Módulos Core (infraestrutura) (`core/`)

| Arquivo | Classes | Funções | Descrição |
| :--- | :--- | :--- | :--- |
| `api_caller.py` | - | - | Chamadas unificadas ao LLM (Groq -> Gemini -> NVIDIA) com retry para 429. |
| `api_comandos.py` | - | - | - |
| `api_manager.py` | - | - | Gerenciador de APIs de LLM cloud — health check + persistência segura. |
| `attachments.py` | - | - | Validation and formatting for user-selected text files. |
| `autoavaliador.py` | - | - | - |
| `autonomous_agent.py` | AutonomousAgent | - |  KAEL AUTONOMOUS AGENT v5.2 - Cria e Corrige jogos automaticamente Fases de CRIA |
| `autonomous_engine.py` | AutonomousEngine | - | - |
| `cache_llm.py` | - | - | Cache de respostas LLM com TTL para evitar chamadas repetidas. |
| `ceo_ai.py` | CEOOrchestrator | - | - |
| `ceo_commands.py` | CEOCommands | - | CEO Commands - Comandos hierárquicos para o Kael. |
| `change_validation.py` | ChangeValidation | - | Runs bounded pre-apply checks against a temporary project copy. |
| `chat_history.py` | - | - | Validation helpers for browser-provided, conversation-scoped chat context. |
| `code_critic.py` | CodeCritic | - | Sistema de avaliação de código gerado pelo Kael. |
| `code_interpreter.py` | - | - | Interpretador de código do Kael: executa Python isolado com timeout. |
| `configuration.py` | - | - | Portable configuration loading and validation for the local Kael runtime. |
| `context_compressor.py` | ContextCompressor | - |  Compressor de Contexto Nativo do Kael Estratégia: Truncamento inteligente + pri |
| `creativity_engine.py` | CreativityEngine | - |  KAEL CREATIVITY ENGINE v1.0 ============================ Motor de criatividade  |
| `dependency_checker.py` | DependencyChecker | - | Verifica e auto-cria arquivos/pastas faltantes para projetos. |
| `docs_rag.py` | DocsRagIndex | - | Local documentation index using SQLite FTS5. |
| `external_apis.py` | GoogleManagerClient | - | Executor Multifunções via API REST do Google Gemini (leve para Termux 4GB RAM). |
| `fallback_manager.py` | - | - | - |
| `file_manager.py` | FileManager | - | File Manager - Gerenciador seguro de arquivos para o Kael. |
| `godot_manager.py` | - | - | - |
| `intent_detector.py` | - | - | Detector de intenções usando LLM para compreensão de linguagem natural. |
| `interpretador_natural.py` | - | - | - |
| `kael_context.py` | KaelContext | - |  KAEL CONTEXT - Contexto central do Kael Carrega configuração, inicializa módulo |
| `kael_memory.py` | KaelMemory | - | Sistema de memória persistente do Kael |
| `kael_sleep.py` | CloudSleepManager | - | - |
| `kael_vision.py` | - | - | - |
| `key_detector.py` | KeyDetector | - | Detecta chaves API faltantes e sugere configuração. |
| `llama_fallback.py` | - | - | Fallback offline usando llama.cpp quando APIs falham. |
| `llama_lifecycle.py` | - | - |  Gerenciador unificado do ciclo de vida do llama-server (porta 8080), estado do  |
| `local_file_workspace.py` | LocalFileWorkspace | - | Bounded file listing and text reads inside individually approved folders. |
| `local_llm.py` | - | - | - |
| `memoria_longo_prazo.py` | - | - | - |
| `memoria_sessao.py` | - | - | - |
| `memory.py` | KaelMemory | - | - |
| `kael_engine.py` | - | - | - |
| `natural_language_executor.py` | - | - | Executor de tarefas baseado em linguagem natural. |
| `notificador.py` | - | - | - |
| `permission_policy.py` | PermissionPolicy | - | Local policy for project-scoped autonomous actions. |
| `personalidade_kael.py` | - | - | - |
| `plugin_bridge.py` | PluginBridge | - | Versioned, validated local protocol for the Roblox Studio plugin. |
| `plugin_loader.py` | KaelPluginManager | - | Carregador unificado de plugins estilo Claude Code para o Kael. |
| `pre_filtro_sensivel.py` | - | - | Extração determinística de dados sensíveis — só cai no LLM se o regex falhar. |
| `executor_trabalhadores.py` | - | - | - |
| `roteador_trabalhadores.py` | - | - | - |
| `project_indexer.py` | ProjectIndexer | - | Safely collects text source files from one explicitly selected local project. |
| `rag_local.py` | RAGLocal | - | - |
| `rate_limiter.py` | RateLimiter | - | Rate limiter simples para a API do Kael. |
| `reflexion_loop.py` | - | - |  reflexion_loop.py - Ciclo de Auto-Aprendizado do Kael Arquitetura: Consultar →  |
| `reparar.py` | - | - | Módulo stub limpo para reparo local no Kael. |
| `resource_dashboard.py` | - | - | Dashboard de recursos do sistema - expõe status via HTTP. |
| `roteador_intencao.py` | - | - | Roteia cada pedido para o motor LOCAL (sensível) ou CLOUD (geral). |
| `sandbox_executor.py` | - | - | - |
| `scheduler.py` | - | - | Agendador de tarefas automáticas do Kael. |
| `secret_manager.py` | - | - | - |
| `secrets_vault.py` | SecretsVault | - | Sistema de gerenciamento de secrets com isolamento por provedor. |
| `semantic_search.py` | SemanticSearch | - | Busca semântica usando TF-IDF e cosseno. |
| `gerenciador_popups.py` | GerenciadorPopups | - |  Gerenciador de Pop-ups e Notificações Visuais para o Kael  |
| `kael_library.py` | - | - | - |
| `kael_system_tools.py` | - | - | - |
| `skill_manager.py` | SkillManager | - | Loads user-enabled, text-only skills without granting tool permissions. |
| `smart_sleep.py` | - | - | - |
| `structured_logger.py` | StructuredLogger, JsonFormatter | - | Sistema de logs estruturados em JSON para análise. |
| `telemetry.py` | _MemoryStatus, _FileTime, SystemTelemetry | - | Lightweight optional host and GPU metrics for the local dashboard. |
| `test_runner.py` | LuauTestRunner, LuauTestGenerator | - |  KAEL TEST RUNNER - Validação e execução de scripts Luau/Roblox Fluxo: validar s |
| `tool_registry.py` | ToolRegistry | - |  KAEL TOOL REGISTRY v5.3 - HUB unificado com /organizar_jogo  |
| `unified_memory.py` | UnifiedMemory | - |  KAEL UNIFIED MEMORY v1.0 ======================== Unifica a memória legada (JSO |
| `validador_chave.py` | - | - | - |
| `vector_store.py` | - | - | Vector store simples usando sqlite-vec para memória de longo prazo. |
| `kael_vision.py` | - | - | - |
| `websocket_manager.py` | WebSocketManager | - | - |
| `websocket_server.py` | - | - | Servidor WebSocket para comunicação multi-dispositivo (Mobile ↔ PC). |

### Skills (habilidades do agente) (`skills/`)

| Arquivo | Classes | Funções | Descrição |
| :--- | :--- | :--- | :--- |
| `kael_executor.py` | - | - | - |
| `skill_auto_healing.py` | - | - | Skill Auto-Healing: Watchdog inteligente que diagnostica, mata zumbis, valida o  |
| `skill_busca_documentacao.py` | - | - | Skill: Busca trechos de documentação oficial via DuckDuckGo HTML (Regex resilien |
| `skill_cache_semantico.py` | - | - | Skill: Cache semântico leve para evitar chamadas repetitivas à API. |
| `skill_explorador.py` | - | - | Modo Explorador v2: detecta inatividade e sugere ações contextuais. |
| `skill_game_bridge.py` | - | - | Bridge para testar código de jogos Godot/Roblox. |
| `skill_gerenciamento_bateria.py` | - | - | Skill: Monitora bateria do dispositivo e sugere modos de preservação. |
| `skill_godot_bridge.py` | - | - | Bridge para testar projetos Godot automaticamente. |
| `skill_reinforcement.py` | QTable | - | Aprendizado por reforço simples: registra quais abordagens funcionam melhor. |
| `skill_watchdog.py` | - | - | Watchdog de recursos: monitora CPU, RAM, bateria e pausa tarefas pesadas. |
| `skill_watchdog_kael.py` | - | - | Watchdog Unificado do Kael: Cura a API 8000 (Flask) e o Motor 8080 (llama.cpp) d |

### Agentes (loops autônomos) (`agents/`)

| Arquivo | Classes | Funções | Descrição |
| :--- | :--- | :--- | :--- |
| `planner.py` | - | - | Agente Planejador: Quebra solicitações complexas em tarefas atômicas antes da ex |
| `react_loop.py` | - | - | Loop ReAct do Kael - Pensar → Agir → Observar. |
| `reflexion_agent.py` | - | - | Agente Reflexion: Analisa erros de validação e gera uma tentativa corrigida. |
| `security_reviewer.py` | - | - | Agente Revisor de Segurança: Analisa código procurando vulnerabilidades antes da |

### Plugins (extensões dinâmicas) (`plugins/`)

| Arquivo | Classes | Funções | Descrição |
| :--- | :--- | :--- | :--- |
| `__init__.py` | - | - | Sistema de plugins do Kael - carrega skills customizadas dinamicamente. |
| `analise_codigo.py` | - | - | Plugin de análise e sugestões para código. |
| `hooks.py` | - | - | - |
| `tools.py` | - | - | - |
| `hooks.py` | - | - | Hook pre_chat para registrar o turno e a mensagem literal do usuário. |
| `tools.py` | - | - | Ferramentas multifunções (TI, Código, Jogos, Escrita Segura e Shell com confirma |
| `web_search.py` | _BingHTMLParser, _DDGHTMLParser, _TextExtractor | - | Busca web leve para Termux usando Bing (RSS/HTML) com fallback no DuckDuckGo. |
| `monitor.py` | - | - | Plugin de monitoramento de sistema em tempo real. |
| `personalidade.py` | - | - | - |
| `plugin_ajuda.py` | - | - | Plugin de ajuda. |
| `plugin_arquivos.py` | - | - | Plugin de gerenciamento de arquivos. |
| `plugin_audio.py` | - | - | Plugin de Text-to-Speech via termux-tts-speak. |
| `plugin_backup.py` | - | - | Plugin de backup automático dos projetos. |
| `plugin_busca_avancada.py` | - | - | Plugin de busca avançada com múltiplas fontes. |
| `plugin_calculadora.py` | - | - | Plugin de exemplo: calculadora. |
| `plugin_clima.py` | - | - | Plugin de exemplo: clima simulado. |
| `plugin_clima_real.py` | - | - | Clima real: OpenWeatherMap (se chave válida) ou Open-Meteo (sem chave). |
| `plugin_correcao_autonoma.py` | - | - | - |
| `plugin_docs.py` | - | - | Plugin de geração automática de documentação. |
| `plugin_fix_deps.py` | - | - | Plugin para verificar e corrigir dependências de projetos. |
| `plugin_git.py` | - | - | Plugin Git Helper - comandos Git seguros para o Kael. |
| `plugin_imagem.py` | - | - | Plugin de geração de imagens via Pollinations.ai (gratuita, sem API key). |
| `plugin_lembrete.py` | - | - | Plugin de lembretes e alarmes. |
| `plugin_musica.py` | - | - | Plugin de controle de música via termux-media-player. |
| `plugin_notas.py` | - | - | Plugin de notas rápidas com subcomandos. |
| `plugin_pesquisa.py` | - | - | Plugin de pesquisa web usando DuckDuckGo Instant Answer API (gratuita). |
| `plugin_pesquisa_brave.py` | - | - | Plugin de pesquisa via Brave Search API (free tier: 2000 req/mês). |
| `plugin_pesquisa_wikipedia.py` | - | - | Plugin de pesquisa na Wikipedia via API oficial (gratuita, ilimitada). |
| `plugin_resultado.py` | - | - | Plugin que reporta o resultado da última tarefa autônoma. |
| `plugin_secrets.py` | - | - | Plugin para gerenciar secrets via chat. |
| `plugin_sistema.py` | - | - | Plugin de informações do sistema Android/Termux. |
| `plugin_status.py` | - | - | Plugin de status do sistema. |
| `plugin_timer.py` | - | - | Plugin de timer/contador. |
| `plugin_tradutor.py` | - | - | Plugin tradutor simples (português ↔ inglês básico). |
| `plugin_tradutor_real.py` | - | - | Plugin tradutor real usando MyMemory API (gratuita, 5000 req/dia). |
| `resumo.py` | - | - | Plugin de resumo de texto usando IA. |
| `status_sistema.py` | - | - | - |

### Rotas HTTP (API Flask) (`routes/`)

| Arquivo | Classes | Funções | Descrição |
| :--- | :--- | :--- | :--- |
| `admin_routes.py` | - | - |  Rotas administrativas, configurações, aprovações e sandbox do Kael.  |
| `chat_helpers.py` | - | - | Funções auxiliares para roteamento de mensagens |
| `chat_routes.py` | - | - | - |
| `dashboard_routes.py` | - | - | - |
| `pc_sync_routes.py` | - | - | - |
| `pulso_routes.py` | - | - | - |

### Ferramentas (comandos) (`tools/`)

| Arquivo | Classes | Funções | Descrição |
| :--- | :--- | :--- | :--- |
| `cmd_autonomo.py` | - | - | Comando /autonomo: executa tarefas de forma autônoma via loop ReAct. |
| `cmd_autonomous.py` | AutonomousEngine | - | Comandos do Modo Autônomo do Kael. |
| `cmd_download.py` | - | - | Approval-gated HTTPS file downloads into the active project. |
| `cmd_floating.py` | - | - | Comandos de detecção/remoção de blocos flutuantes em lotes. |
| `cmd_game.py` | GameBridge | - | Comandos de desenvolvimento de jogos (Game Bridge). |
| `cmd_godot.py` | - | - | Authorized headless validation commands for Godot projects. |
| `cmd_organizar.py` | - | - |  Tool: Organizar Jogo Existente Pega todos os scripts do Studio, analisa bugs, r |
| `cmd_plugin.py` | - | - | Gerenciador de plugins estilo Claude Code via chat (/plugin). |
| `cmd_research.py` | - | - | Comando de pesquisa web de referência. |
| `cmd_studio.py` | - | - | Comandos para interagir com o plugin do Roblox Studio. |
| `cmd_system.py` | - | - | Comandos de sistema do Kael. |
| `cmd_test.py` | - | - |  KAEL TEST COMMANDS - Comandos de teste para o chat  |
| `file_download.py` | DownloadError | - | Bounded HTTPS downloads into an explicitly selected project folder. |
| `floating_detector.py` | FloatingDetector | - |  ============================================================ KAEL FLOATING DETE |
| `game_bridge.py` | GameBridge | - |  KAEL GAME BRIDGE - Ponte entre o Kael e os motores de jogo  |
| `godot_runner.py` | GodotRunner | - | Runs a bounded Godot headless editor validation for an authorized local project. |
| `studio_bridge.py` | KaelContext, ToolRegistry | - |  ============================================================ KAEL API SERVER v5 |
| `web_research.py` | WebResearch | - |  ============================================================ KAEL WEB RESEARCH  |

### Comandos (handlers) (`commands/`)

| Arquivo | Classes | Funções | Descrição |
| :--- | :--- | :--- | :--- |
| `autonomo.py` | - | - | Handler do comando /autonomo — executa tarefas via loop ReAct. |

### Web (dashboard) (`web/`)

| Arquivo | Classes | Funções | Descrição |
| :--- | :--- | :--- | :--- |
| `dashboard.py` | - | - | Dashboard web do Kael com gráficos em tempo real. |
| `dashboard_auth.py` | - | - | Dashboard web do Kael com autenticação básica. |

### Scripts utilitários (`scripts/`)

| Arquivo | Classes | Funções | Descrição |
| :--- | :--- | :--- | :--- |
| `agente_codigo.py` | - | - | - |
| `aprendizado_kael.py` | - | - | - |
| `auditar_limpeza.py` | - | - | Diagnóstico (dry-run), checagem de integridade e limpeza segura por perfil. |
| `auditor_kael.py` | - | - | - |
| `auditoria_enxuta.py` | - | - | Auditoria rápida de backups, logs, integridade e memória do Kael. |
| `auto_evolucao.py` | - | - | Motor de auto-evolução: pesquisa ativamente por melhorias e registra os insights |
| `automacao_kael.py` | - | - | Rotina unificada de automação do Kael no Termux/Android. |
| `backup_docs.py` | - | - | Utilitário de backup do Kael em ~/storage/shared/Documents. |
| `backup_kael.py` | - | - | Create a source-only Kael archive without local state or private settings. |
| `bateria_avaliacao_kael.py` | - | - | - |
| `check_updates.py` | - | - | Verifica atualizações do Kael com segurança (requer aprovação). |
| `cliente_pc_kael.py` | - | - |  Cliente de sincronizacao bidirecional do Kael para PC Windows. Uso no Windows:  |
| `consciencia_kael.py` | - | - | - |
| `consolidar_memoria_semanal.py` | - | - | Consolida diários antigos em memória de longo prazo e arquiva. |
| `contexto_higiene.py` | - | - | Camadas de economia de contexto para o Kael: 1. RTK: compacta saídas longas de t |
| `controle_apps.py` | - | - | - |
| `diagnose_kael.py` | - | - | Read-only-ish diagnostics for the portable Kael installation. |
| `diagnostico_kael.py` | - | - | Resumo rápido de saúde do Kael: disco, portas, banco e lições. |
| `extrair_padroes.py` | - | - | Extrai padrões técnicos e soluções validadas do Kael para data/padroes_extraidos |
| `ferramenta_midia.py` | - | - | - |
| `gerador_luau_aethelgard.py` | - | - | Gerador e validador modular de scripts Luau para Ecos de Aethelgard. |
| `gerar_mapa.py` | - | - | Gera mapa completo do projeto Kael em Markdown. |
| `github_busca.py` | - | - | - |
| `heartbeat_kael.py` | - | - | Heartbeat e identidade enxuta estilo OpenClaw para o Kael no Termux. |
| `iniciar_kael.py` | - | - | Inicializador único do Kael: prepara ambiente, sobe llama-server (8080) e api_se |
| `inspecao_validador.py` | - | - | - |
| `installador_inteligente_kael.py` | - | - | Instalador Inteligente do Kael: Detecta hardware e baixa o modelo ideal. |
| `interpretador_intencao.py` | - | - | - |
| `kael_anti_hallucination.py` | - | - |  kael_anti_hallucination.py - Camada de Defesa contra Alucinação =============== |
| `kael_apps_router.py` | - | - | - |
| `kael_chat.py` | - | - | Chat de terminal estilo VC Coder para o Kael (llama.cpp :8080 ou API :8000). |
| `kael_janela.py` | - | - | Abre a interface do Kael em janela própria e leve via pywebview (sem navegador). |
| `kael_viva_voz.py` | - | - |  Viva-voz continuo e leve do Kael no Android/Termux. Prioriza rotas locais (sem  |
| `kael_voz_assistente.py` | - | - |  Assistente de voz nativo do Kael para Android (sem navegador). Usa Termux:API ( |
| `manutencao_periodica.py` | - | - | Rotina leve de manutenção: limpa caches/logs e rotaciona backups antigos. |
| `memoria_feedback.py` | - | - | - |
| `meta_engenheiro.py` | - | - | Modo Meta-Engenheiro do Kael: Auto-aprimoramento com Fallback Automático de APIs |
| `otimizador_hardware.py` | - | - | - |
| `pacote_pc.py` | - | - | Gera pacote .zip limpo do Kael para migração/sincronização no PC (F:\PortableAI) |
| `permissoes_kael.py` | - | - | Gerenciador de solicitações de permissão (Aceitar / Recusar) para o Kael. |
| `planejador_autonomo.py` | - | - | - |
| `pulso_proativo.py` | PulsoProativo | - | Monitoramento proativo em segundo plano (Daemon Thread) sem acordar o LLM. |
| `pulso_vivo.py` | - | - | Checagem leve ao ficar online para registrar um aviso proativo curto. |
| `receptor_lan.py` | ReceptorHandler | - | - |
| `rede_local.py` | - | - | - |
| `resumo_status.py` | - | - | Resumo rápido de memória, regras aprendidas, tarefas e saúde do Kael. |
| `skills_kael.py` | - | - | Catálogo e consulta leve de skills sob demanda para o Kael. |
| `testar_buscas.py` | - | - | Testa todos os plugins de busca. |
| `testar_ias.py` | - | - | Diagnóstico Inteligente: Teste abrangente de modelos disponíveis na API. |
| `testar_todos_plugins_busca.py` | - | - | Testa todos os plugins de busca disponíveis. |
| `validar_lote_luau.py` | - | - | Valida em lote todos os scripts Luau no projeto Ecos de Aethelgard. |
| `validar_luau.py` | - | - | Validador estático pré-envio de scripts Luau para o Ecos de Aethelgard. |
| `visao_gamedev.py` | - | - | Coleta contexto estruturado de projeto (Roblox/Luau, Godot, Web) para o Kael. |
| `voz_kael.py` | - | - | Interface de voz bidirecional para o Kael via Termux:API. |

---

## 📱 APK Kotlin (`android_assist/`)

| Arquivo | Função |
| :--- | :--- |
| `KaelAssistActivity.kt` | Activity principal - UI do chat, menu, persistência |
| `KaelAssistService.kt` | Service background - mantém Kael ativo |
| `KaelAssistSession.kt` | Sessão de voz - integração com assistente do Android |
| `KaelDatabase.kt` | SQLite - persistência de conversas |
| `KaelNotifier.kt` | Componente Kotlin |
| `KaelRecognitionService.kt` | Reconhecimento de voz - speech-to-text |
| `KaelSearch.kt` | Componente Kotlin |
| `KaelWebSocket.kt` | Cliente WebSocket - comunicação multi-dispositivo |

---

## ⚙️ Configurações

| Arquivo/Pasta | Função | Sensível |
| :--- | :--- | :--- |
| `apis/*.json` | Chaves de API (Groq, Gemini, Nvidia, OpenAI) | 🔴 SIM (no .gitignore) |
| `config_apis.json` | Config legado de APIs | 🔴 SIM (no .gitignore) |
| `data/*.json` | Estado volátil (cache, watchdog, notas) | 🟡 Parcial |
| `data/*.db` | Bancos SQLite (conversas, memória) | 🟡 Parcial |

---

## 📦 Dependências Externas

| Pacote | Uso | Status |
| :--- | :--- | :--- |
| `flask` | Dashboard web (porta 8001) | ✅ Instalado |
| `websockets` | Servidor WebSocket (porta 8765) | ✅ Instalado |
| `requests` | Chamadas HTTP às APIs | ✅ Instalado |
| `sqlite3` | Bancos locais | ✅ Nativo |
| `llama.cpp` | Fallback offline (porta 8080) | ⚠️ Opcional |
| `godot` | Bridge de testes de jogos | ⚠️ Opcional |

---

## 🌐 Portas Utilizadas

| Porta | Serviço | Protocolo |
| :--- | :--- | :--- |
| 8000 | Kael API (Flask) | HTTP |
| 8001 | Dashboard Web | HTTP |
| 8080 | llama.cpp server | HTTP |
| 8765 | WebSocket multi-dispositivo | WS |

---

## 🔄 Fluxo de Dados

```
┌─────────────────────────────────────────────────┐
│  APK Kael Assist (Kotlin)                       │
│  - UI chat + menu ☰                            │
│  - SQLite (conversas)                           │
│  - WebSocket client (porta 8765)                │
└────────────────────┬────────────────────────────┘
                     │ HTTP POST /chat
                     ▼
┌─────────────────────────────────────────────────┐
│  Kael API (Flask - porta 8000)                  │
│  - routes/chat_routes.py (roteador)             │
│  - plugins/ (handlers dinâmicos)                │
│  - commands/autonomo.py (loop ReAct)            │
└────────────────────┬────────────────────────────┘
                     │
         ┌───────────┼───────────┐
         ▼           ▼           ▼
┌─────────────┐ ┌──────────┐ ┌──────────────┐
│ api_caller  │ │ executor │ │  watchdog    │
│ + cache     │ │ (sandbox)│ │  (recursos)  │
│ + fallback  │ └──────────┘ └──────────────┘
│ (llama.cpp) │
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────────────────────┐
│  APIs Externas: Groq → Gemini → Nvidia          │
│  Fallback: llama.cpp local (porta 8080)         │
└─────────────────────────────────────────────────┘
```

---

## ⌨️ Comandos Disponíveis

### Sistema
| Comando | Função |
| :--- | :--- |
| `/status` | Dashboard de recursos |
| `/ajuda` | Lista comandos |
| `/autonomo <tarefa>` | Modo autônomo (ReAct) |

### Plugins
| Comando | Função |
| :--- | :--- |
| `/calc <expressão>` | Calculadora |
| `/clima [cidade]` | Clima simulado |
| `/traduzir <texto>` | Tradução PT↔EN |
| `/agora` | Hora atual |
| `/timer <segundos>` | Countdown |
| `/nota <texto>` | Salvar nota |
| `/nota` (vazio) | Listar notas |

---

## 🔧 Manutenção

### Comandos Úteis
```bash
# Gerar este mapa
python3 scripts/gerar_mapa.py

# Verificar integridade
find . -name '*.py' -exec python3 -m py_compile {} \;

# Listar APIs configuradas
ls -la apis/

# Ver logs recentes
tail -50 kael.log
```

### Backup
```bash
# Backup completo (exceto .gitignore)
tar -czf kael_backup_$(date +%Y%m%d).tar.gz --exclude='.git' --exclude='apis' Kael_ia/

# Backup só das chaves (manual)
cp -r apis/ ~/backup_chaves_kael/
```

---

## 🗓️ Roadmap Futuro

- [ ] Integrar vector_store no react_loop (memória contextual real)
- [ ] Dashboard web com autenticação
- [ ] Plugin de imagem (geração via API)
- [ ] Plugin de música (controle do player)
- [ ] Multi-modelo distribuído (celular + PC)
- [ ] Marketplace de plugins (comunidade)

---

*Documento gerado automaticamente. Última atualização: 11/12/2026 09:24*