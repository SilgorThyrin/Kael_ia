# 🧠 Mapa de Arquitetura Completo do Kael AI

Este documento é a **Fonte da Verdade** para desenvolvedores humanos e para o **Meta-Engenheiro do Kael** (IA que auto-avalia e melhora o código). Ele mapeia todos os componentes, fluxos de dados e regras de segurança do ecossistema.

---

## 🏛️ 1. Visão Geral e Filosofia

O Kael é um agente de IA autônomo, **Privacy-First** e **Híbrido**, projetado para rodar em Android (Termux) e Windows.
- **Arquitetura Elefante-Peixinho**: Separa tarefas leves/locais (Peixinho: sistema, sanitização, roteamento) de tarefas pesadas (Elefante: IA Externa via API ou Modelo Local 7B no PC).
- **Segurança em Primeiro Lugar**: Dados sensíveis **nunca** são enviados crus para APIs externas. O sistema usa sanitização e sandboxing.
- **Auto-Evolução**: O Kael possui ferramentas para pesquisar melhorias, validar seu próprio código e registrar aprendizados.

---

## 🔄 2. Fluxo de Dados (Ciclo de Vida de uma Requisição)

1. **Entrada**: Usuário fala (STT) ou digita no `KaelAssist.apk` (Android) ou via terminal/web.
2. **Roteamento (Peixinho)**: O `api_server.py` recebe a requisição. O roteador classifica a intenção.
   - *Comando de sistema/mídia*: Executado localmente via `scripts/` (ex: `controle_apps.py`).
3. **Sanitização**: Se for tarefa complexa, o contexto é limpo (remoção de chaves de API, paths sensíveis) antes de sair do dispositivo.
4. **Processamento (Elefante)**: O pedido sanitizado vai para a IA Externa (Groq/Gemini) ou é delegado ao PC Windows via `fila_pc.json` / rede local.
5. **Validação**: Se for código (ex: Luau), passa pelo `scripts/validar_luau.py` ou `validar_lote_luau.py`.
6. **Saída**: A resposta é enviada de volta ao APK, onde o `TextToSpeech` nativo a lê em voz alta e exibe na UI.

---

## 📂 3. Mapa Completo de Diretórios e Arquivos

### 🚪 Gateway, Núcleo e Inicialização (Raiz `/`)
- `kael_app.py`: Gerenciador mestre de processos (start, stop, status, acordar motor).
- `api_server.py`: Servidor Flask principal. Expõe endpoints `/chat`, `/chat/stream`, `/health`, `/kael-sleep`.
- `kael_core.py`: Núcleo cognitivo, carregamento modular e política de permissões.
- `kael_startup.py` / `kael_engine.py`: Scripts de inicialização e motor de execução.
- `conversar.py` / `limpar.py`: Utilitários de CLI para interação rápida e limpeza.
- `lista_modelos_aprovados.py`: Valida quais modelos podem ser carregados.
- `start_llama.sh` / `start_llama_smart.sh` / `start_motor_zumbi.sh`: Scripts de shell para gerenciar o `llama-server` (wake-on-demand e auto-sleep).
- `testar_apis.py` / `testar_tempos.py`: Scripts de diagnóstico de conectividade e performance.
- `game_manager.py` / `game_critic.py`: Gerenciamento e crítica de estado de jogos (Godot/Roblox).
- `auto_evolucao.py`: (Raiz) Motor de pesquisa ativa por melhorias (fallback/legacy).

### 🧠 Cérebro e Roteamento (`/core`)
- `core/llama_lifecycle.py`: Gerencia o ciclo de vida do `llama-server` (acorda/dorme para economizar RAM).
- `core/ceo_ai.py`: Orquestrador de alto nível de tarefas.
- `core/executor_trabalhadores.py` / `core/roteador_trabalhadores.py`: Distribuição de tarefas entre threads/workers.
- `core/roteador_cognitivo.py` *(Em evolução)*: O "Guardião" que decide entre processamento local, externo ou delegação ao PC.
- `core/sanitizador_cognitivo.py` *(Em evolução)*: Remove dados sensíveis antes de enviar prompts para a nuvem.

### 🛠️ Ferramentas, Skills e Automação (`/scripts`)
- `meta_engenheiro.py`: **Auto-aprimoramento**. Analisa um módulo, sugere patches via IA Externa, aplica em `sandbox_meta/` e valida com `py_compile`.
- `auto_evolucao.py`: **Pesquisa Ativa**. Busca na web (via `urllib` nativo) por melhorias e salva em `data/aprendizado_kael.json`.
- `pulso_proativo.py`: **Daemon de Background**. Monitora silenciosamente a `fila_pc.json` e a pasta do projeto Roblox, disparando `termux-notification` apenas quando há novidades.
- `pulso_vivo.py` / `heartbeat_kael.py`: Registra o estado do sistema e responde instantaneamente a saudações.
- `contexto_higiene.py`: Filtra, compacta e protege a janela de tokens (RTK, context-mode, Headroom).
- `skills_kael.py` / `extrair_padroes.py`: Injeta skills compatíveis com a intenção e extrai padrões de uso.
- `gerador_luau_aethelgard.py` / `validar_luau.py` / `validar_lote_luau.py` / `visao_gamedev.py`: Pipeline de Gamedev. Gera e valida scripts Roblox (Luau) com boas práticas.
- `kael_apps_router.py` / `controle_apps.py` / `interpretador_intencao.py` / `permissoes_kael.py` / `ferramenta_midia.py`: Controle do Android (abrir apps, música, alarmes, exportar mídia).
- `auditoria_enxuta.py` / `automacao_kael.py`: Rotaciona backups, poda logs e chama a `consolidar_memoria_semanal.py`.
- `consolidar_memoria_semanal.py`: Lê diários antigos, extrai insights e arquiva em `MEMORY.md`.
- `voz_kael.py`: Interface de voz bidirecional (STT/TTS) via Termux:API (fallback para o APK).
- `instalador_inteligente_kael.py`: Detecta SO e hardware (RAM/GPU) e baixa o modelo `.gguf` ideal.

### 📱 Interface Nativa Android (`/android_assist`)
- `AndroidManifest.xml`: Permissões (`RECORD_AUDIO`, `INTERNET`, `MANAGE_EXTERNAL_STORAGE`).
- `src/main/kotlin/com/kael/assist/KaelAssistActivity.kt`: Atividade principal. Gerencia UI, `SpeechRecognizer` (STT) e `TextToSpeech` (TTS) em `pt-BR`, e comandos de voz para auto-evolução.
- `KaelAssistService.kt` / `KaelAssistSession.kt` / `KaelRecognitionService.kt`: Serviços de background e reconhecimento de voz do Android.
- `build_apk_termux.sh`: Script para compilar o APK diretamente no Termux.

### 🔌 Plugins e Integrações (`/plugins`)
- `plugins/roblox/PortableAI_Assistant.lua`: Plugin base para comunicação com o Roblox Studio.
- `plugins/roblox/KaelBridgePlugin.lua`: Ponte bidirecional para receber código do celular e devolver erros do Output do Studio.

### 🧠 Memória, Dados e Configuração (`/data` e `/config`)
- `data/aprendizado_kael.json`: Registro de sucessos, falhas e insights do Meta-Engenheiro e Auto-Evolução.
- `data/skills_kael.json` / `data/padroes_extraidos.json` / `data/modelos_aprovados.json` / `data/tarefas.json`: Configurações de comportamento e estado versionáveis.
- `data/diario/` e `MEMORY.md`: Memória de longo prazo. Diários diários consolidados semanalmente.
- `config/config_apis.json` (ou `.env` na raiz): **O Cofre**. Armazena chaves de API e configurações sensíveis. *Nunca versionado no Git*.

### 📚 Documentação e Infraestrutura (Raiz `/`)
- `ARQUITETURA_KAEL.md`: Este arquivo. O manual de instruções oficial.
- `README.md`: Visão geral do projeto e guia de instalação rápida.
- `SOUL.md` / `HEARTBEAT.md`: Definições de identidade, tom de voz e ritmo do agente (OpenClaw).
- `requirements.txt`: Dependências Python mínimas (sem compilação Rust).
- `.gitignore`: Regras estritas para proteger dados voláteis e sensíveis.
- `instalar_kael_windows.bat`: Instalador nativo para Windows (detecta GPU NVIDIA e instala o modelo 7B).

---

## 🛡️ 4. Regras de Segurança e Manutenção (Leis do Kael)

1. **Nunca commitar chaves de API**: O `.gitignore` bloqueia `config_apis.json`, `.env` e `*.db`.
2. **Sandboxing Obrigatório**: Qualquer modificação automática de código pelo Meta-Engenheiro *deve* passar pelo diretório `sandbox_meta/` e pela validação `py_compile` antes de tocar nos arquivos reais.
3. **Sanitização de Contexto**: Antes de enviar qualquer prompt para APIs externas, o sistema deve varrer e substituir padrões de senhas, tokens e paths locais por `[REDACTED]`.
4. **Dependências Leves**: O `requirements.txt` é mantido mínimo. Evitar bibliotecas que exigem compilação Rust (como `primp` ou `pydantic-core`) para garantir compatibilidade com Termux/Android.
5. **Preservação de Estado**: Arquivos em `data/` que são apenas estado volátil (ex: `fila_pc.json`, `ultimas_mensagens.json`) devem estar no `.gitignore`.

---

## 🚀 5. Guia para o Meta-Engenheiro (IA)

Se você (IA) está lendo este arquivo para melhorar o Kael, siga este protocolo estrito:
1. **Leia este arquivo** para entender o contexto macro e as dependências entre módulos.
2. **Analise o módulo alvo** e identifique gargalos de performance, segurança ou legibilidade.
3. **Gere patches** que sejam compatíveis com Python 3.10+ e não quebrem a arquitetura híbrida ou as regras de sanitização.
4. **Respeite o Sandbox**: Nunca sugira alterações diretas em arquivos de produção sem passar pelo fluxo de validação do `meta_engenheiro.py`.
5. **Registre o Aprendizado**: Sempre atualize `data/aprendizado_kael.json` com o resultado da sua intervenção (sucesso ou falha).

---

## 🐘 6. OpenSet-LLM: O Cérebro de Elefante (Windows Only)

O **OpenSet-LLM** é um motor de inferência que roda modelos de 27B parâmetros **apenas em CPU** (sem GPU), usando apenas 8GB de RAM. Ele é instalado automaticamente pelo instalador inteligente do Kael quando detecta um PC Windows com CPU compatível (AVX-512).

### Como Funciona no Ecossistema:
- **No Celular (Android):** Incompatível (CPU ARM não tem AVX-512). Usa `llama.cpp` com modelos 0.5B/1.5B.
- **No PC (Windows):** O instalador detecta CPU moderna + 8GB RAM e oferece instalar o OpenSet-LLM.
- **API:** Expõe endpoint OpenAI-compatible em `http://127.0.0.1:8000/v1`.
- **Vantagem:** Libera 100% da GPU (GTX 1060) para o Roblox Studio enquanto a IA roda na CPU.

### Configuração no `config_apis.json`:
```json
"openset_local_pc": {
  "base_url": "http://127.0.0.1:8000/v1",
  "api_key": "local-no-need",
  "model": "qwen-27b-ternary"
}
```

### Prioridade no Fallback:
1. Groq (rápido, tarefas médias)
2. OpenSet Local PC (27B, tarefas complexas de código)
3. Gemini/NVIDIA (backup em nuvem)

### Arquivos Relacionados:
- `scripts/instalar_openset_windows.ps1`: Instala o OpenSet no Windows.
- `scripts/installador_inteligente_kael.py`: Detecta compatibilidade e oferece instalação.
- `iniciar_openset.bat`: Inicia o servidor OpenSet local.
