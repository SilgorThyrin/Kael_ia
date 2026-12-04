# 🧠 Mapa de Arquitetura do Kael AI

Este documento serve como guia oficial para desenvolvedores humanos e para o próprio **Meta-Engenheiro do Kael** (IA que auto-avalia o código). Ele explica como os componentes se interligam, o fluxo de dados e as regras de segurança.

---

## 🏛️ 1. Visão Geral e Filosofia

O Kael é um agente de IA autônomo, **Privacy-First** e **Híbrido**, projetado para rodar em Android (Termux) e Windows.
- **Arquitetura Elefante-Peixinho**: Separa tarefas leves e locais (Peixinho: controle de sistema, sanitização, roteamento) de tarefas pesadas (Elefante: IA Externa via API ou Modelo Local 7B no PC).
- **Segurança em Primeiro Lugar**: Dados sensíveis (senhas, arquivos locais) **nunca** são enviados crus para APIs externas. O sistema usa sanitização e sandboxing.
- **Auto-Evolução**: O Kael possui ferramentas para pesquisar melhorias, validar seu próprio código e registrar aprendizados.

---

## 🔄 2. Fluxo de Dados (Ciclo de Vida de uma Requisição)

1. **Entrada**: Usuário fala ou digita no `KaelAssist.apk` (Android) ou via terminal.
2. **Roteamento (Peixinho)**: O `api_server.py` recebe a requisição. O roteador classifica a intenção.
   - *Se for comando de sistema/mídia*: Executado localmente via `scripts/` (ex: `controle_apps.py`).
   - *Se for tarefa complexa*: O contexto é sanitizado (remoção de chaves de API, paths sensíveis) e enviado para a IA Externa (Groq/Gemini) ou delegado ao PC Windows via `fila_pc.json`.
3. **Processamento (Elefante)**: A IA Externa ou o Modelo Local (llama.cpp no PC) gera a resposta ou o código.
4. **Validação**: Se for código (ex: Luau), passa pelo `scripts/validar_luau.py` antes de ser entregue.
5. **Saída**: A resposta é enviada de volta ao APK, onde o `TextToSpeech` nativo a lê em voz alta.

---

## 📂 3. Mapa de Diretórios e Arquivos Principais

### 🚪 Gateway e Núcleo (`/` e `/core`)
- `kael_app.py`: Gerenciador de processos do sistema (start, stop, status).
- `api_server.py`: Servidor Flask principal. Expõe endpoints `/chat`, `/chat/stream`, `/health`.
- `core/llama_lifecycle.py`: Gerencia o "Wake-on-Demand" do `llama-server` (acorda o modelo local apenas quando necessário para economizar RAM).
- `core/roteador_cognitivo.py` *(Em evolução)*: O "Guardião" que decide entre processamento local, externo ou delegação ao PC.

### 🛠️ Ferramentas e Habilidades (`/scripts`)
- `meta_engenheiro.py`: **Auto-aprimoramento**. Analisa um módulo, sugere patches via IA Externa, aplica em um `sandbox_meta/` e valida com `py_compile` antes de qualquer alteração real.
- `auto_evolucao.py`: **Pesquisa Ativa**. Busca na web (via `urllib` nativo, sem dependências pesadas) por melhorias e salva em `data/aprendizado_kael.json`.
- `pulso_proativo.py`: **Daemon de Background**. Monitora silenciosamente a `fila_pc.json` e a pasta do projeto Roblox, disparando `termux-notification` apenas quando há novidades.
- `gerador_luau_aethelgard.py` & `validar_lote_luau.py`: Pipeline de Gamedev. Gera e valida scripts Roblox (Luau) com boas práticas (ex: `Instance.new` com Parent).
- `instalador_inteligente_kael.py`: Detecta o SO e hardware (RAM/GPU) e baixa o modelo `.gguf` ideal (0.5B/1.5B para Android, 7B para Windows com NVIDIA).

### 📱 Interface Nativa Android (`/android_assist`)
- `KaelAssistActivity.kt`: Atividade principal do APK. Gerencia a UI, `SpeechRecognizer` (STT) e `TextToSpeech` (TTS) em `pt-BR`.
- `build_apk_termux.sh`: Script para compilar o APK diretamente no Termux.

### 🧠 Memória e Dados (`/data` e `/config`)
- `data/aprendizado_kael.json`: Registro de sucessos, falhas e insights do Meta-Engenheiro e Auto-Evolução.
- `data/diario/` e `MEMORY.md`: Memória de longo prazo. Diários diários são consolidados semanalmente por `scripts/auditoria_enxuta.py`.
- `config/config_apis.json` (ou `.env`): **O Cofre**. Armazena chaves de API e configurações sensíveis. *Nunca versionado no Git*.

---

## 🛡️ 4. Regras de Segurança e Manutenção

1. **Nunca commitar chaves de API**: O `.gitignore` bloqueia `config_apis.json`, `.env` e `*.db`.
2. **Sandboxing Obrigatório**: Qualquer modificação automática de código pelo Meta-Engenheiro *deve* passar pelo diretório `sandbox_meta/` e pela validação `py_compile` antes de tocar nos arquivos reais.
3. **Sanitização de Contexto**: Antes de enviar qualquer prompt para APIs externas, o sistema deve varrer e substituir padrões de senhas, tokens e paths locais por `[REDACTED]`.
4. **Dependências Leves**: O `requirements.txt` é mantido mínimo. Evitar bibliotecas que exigem compilação Rust (como `primp` ou `pydantic-core` antigo) para garantir compatibilidade com Termux/Android.

---

## 🚀 5. Guia para o Meta-Engenheiro (IA)

Se você (IA) está lendo este arquivo para melhorar o Kael, siga este protocolo:
1. **Leia este arquivo** para entender o contexto macro.
2. **Analise o módulo alvo** e identifique gargalos de performance, segurança ou legibilidade.
3. **Gere patches** que sejam compatíveis com Python 3.10+ e não quebrem a arquitetura híbrida.
4. **Respeite o Sandbox**: Nunca sugira alterações diretas em arquivos de produção sem passar pelo fluxo de validação do `meta_engenheiro.py`.
5. **Registre o Aprendizado**: Sempre atualize `data/aprendizado_kael.json` com o resultado da sua intervenção.
