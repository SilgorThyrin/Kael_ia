# 🔧 Kael IA — Guia de Manutenção

Guia prático. Última atualização: 14/Dez/2026.

## 🚀 Comandos essenciais

### Iniciar
    cd ~/Kael_ia && nohup python3 kael_app.py start > kael.log 2>&1 & disown

### Parar
    pkill -9 -f python

### Reiniciar (padrão seguro)
    find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null
    pkill -9 -f python 2>/dev/null; sleep 3
    nohup python3 kael_app.py start > kael.log 2>&1 & disown
    sleep 10
    curl -s http://127.0.0.1:8000/chat/status | python3 -m json.tool

### Ver logs
    tail -f data/kael_server.log
    grep "CREATIVE\|AUTONOMO" data/kael_server.log | tail -20

### Testar saúde
    curl -s http://127.0.0.1:8000/chat/status
    curl -s -m 2 -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8000/
    timeout 3 curl -s -N http://127.0.0.1:8000/system_stats_stream  # SSE

### Validar sintaxe Python
    python3 -c "import ast; ast.parse(open('arquivo.py').read())"

### Rodar testes
    pytest tests/ -v

## 📁 Onde fica o quê

### Secrets (nunca commitar)
- `.env` — chaves de API
- `config_apis.json` — provedores + chaves (chmod 600)
- `~/.kael_vault.json` — cofre de senhas
- `~/.kael_sessao.json` — memória cross-turn
- `~/.kael_modo_atual.json` — modo de personalidade
- `.kael_keys/` — chaves RSA (criado por secrets_vault)

### Módulos core (core/)
- `autonomous_engine.py` — loop autônomo (planeja, executa, reflete)
- `creativity_engine.py` — banco de ideias criativas
- `orchestrator.py` — orquestrador (RAG → Web → APIs → LLMs)
- `godot_pipeline.py` / `roblox_pipeline.py` — geração de código
- `code_critic.py` — validação estática GDScript/Luau
- `secrets_vault.py` — criptografia RSA-2048
- `fallback_manager.py` — fallback cloud (Groq/Gemini/NVIDIA)
- `rag_local.py` — RAG SQLite FTS5

### Rotas (routes/)
- `chat_routes.py` — `/chat`, `/chat/stream`, `/chat/status`
- `admin_routes.py` — `/` (serve HTML), admin
- `dashboard_routes.py` — `/system_stats_stream` (SSE)

### Plugins (plugins/)
- `plugin_correcao_autonoma.py` — `/corrigir_visual`
- `plugin_seguranca.py` — `/scan_seguranca` (GRIM)
- `plugin_resultado.py` — `/resultado`, `/ultimo_resultado`

### Runtime (não commitar)
- `kael_knowledge/ideias_criativas.json`
- `kael_knowledge/autonomous_tasks.db`
- `data/kael_server.log`

## 🐛 Problemas conhecidos

### Gemini 503 / timeout
**Causa:** picos de demanda ou quota estourada
**Fix:** automático — fallback_manager tenta Groq/NVIDIA/etc

### `_plan_task` falha ao parsear JSON
**Sintoma:** `[AUTONOMO] Falha ao parsear plano: [...]` truncado
**Causa:** LLM devolveu JSON malformado (timeout ou resposta cortada)
**Fix:** re-run via `/tarefa ...` ou `/retomar_tarefa ID`

### Plugin `correcao_autonoma` pode falhar
**Sintoma:** `ImportError: cannot import name 'registrar_acao'`
**Fix:** plugin tem try/except (v5.1+). Se voltar, verificar import

## ⚠️ Armadilhas comuns

1. **NUNCA** use `code.replace()` com string multi-linha. Falha silenciosa se whitespace/acento/crase/emoji diferem. Use regex `^(\s*)...` para capturar indentação, ou substitua linha por linha.

2. **NUNCA** edite `api_server.py` com regex. É ~2000 linhas e frágil. Crie um Blueprint em `routes/` e registre com `app.register_blueprint(...)`.

3. **SEMPRE** `flush=True` em `print()` chamado em background (senão não aparece no nohup).

4. **SEMPRE** backup antes de mexer em `autonomous_engine.py` (1000+ linhas, coração do loop).

5. **SEMPRE** commit imediatamente após fix funcionar. Não deixe trabalho local pra trás — se algo quebrar, perde tudo.

6. **NÃO commitar** `kael_knowledge/`, `data/`, `*.bak`, `.env`, `config_apis.json`.


7. **SEMPRE quote o EOF** em heredocs que contenham backticks (`exemplo`). Use `<< 'EOF'` (aspas simples), nunca `<< EOF`. Sem quotes, o bash expande `` `exemplo` `` como comando antes do Python ver o texto — resultado: conteúdo silenciosamente vazio. Foi exatamente o que aconteceu em 14/Dez nos arquivos de status/roadmap/arquitetura.

## 🧪 Fluxo para aplicar patch

1. Backup: `cp arquivo.py arquivo.py.bak_YYYYMMDD`
2. Editar com cuidado
3. Validar sintaxe: `python3 -c "import ast; ast.parse(open('arquivo.py').read())"`
4. Testar: reiniciar servidor, rodar caso de teste
5. Commit + push
6. Documentar em `docs/STATUS_ATUAL.md`

## 📊 Estrutura de commits

- `feat:` nova funcionalidade
- `fix:` correção de bug
- `docs:` documentação
- `chore:` manutenção, tarefas menores
- `refactor:` refatoração sem mudança de comportamento
