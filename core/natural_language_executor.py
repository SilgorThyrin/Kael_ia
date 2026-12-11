"""Executor de tarefas baseado em linguagem natural."""
from core.rag_local import RAGLocal
import json
import re
from pathlib import Path
from .intent_detector import detectar_intencao, deve_ativar_autonomo

def _pre_deterministica(mensagem: str):
    """Roteamento rápido sem LLM para intents óbvios."""
    m = mensagem.lower()
    if any(k in m for k in ("qual o resultado","resultado da tarefa","o que voce fez",
            "o que você fez","como ficou","ultimo resultado","último resultado")):
        return {"intent":"gerenciar_resultado","confidence":0.95,"params":{}}
    if any(k in m for k in ("clima", "previsão", "previsao")):
        mm = re.search(r"\bem\s+([a-zà-ú\s]+)$", m)
        cidade = mm.group(1).strip() if mm else "São Paulo"
        return {"intent": "clima", "confidence": 0.95, "params": {"cidade": cidade}}
    return None


def _salvar_resultado_nl(objetivo, r):
    """Grava o resultado do loop autônomo em data/ultimo_autonomo.json."""
    try:
        import json as _j
        from pathlib import Path
        from datetime import datetime as _dt
        data = _P(__file__).resolve().parent.parent / "data"
        data.mkdir(parents=True, exist_ok=True)
        payload = {
            "status": "concluido" if r.get("success") else "falhou",
            "objetivo": objetivo,
            "resultado": str(r.get("resultado") or r.get("erro") or "")[:1500],
            "iteracoes": r.get("iteracoes"),
            "timestamp": _dt.now().isoformat(),
            "origem": "nl",
        }
        (data / "ultimo_autonomo.json").write_text(_j.dumps(payload, ensure_ascii=False, indent=2))
        try:
            from core.notificador import enviar_notificacao_conclusao
            _ic = "✅" if payload["status"] == "concluido" else "❌"
            _txt = _ic + " " + str(objetivo) + " | " + payload["resultado"][:400]
            enviar_notificacao_conclusao(_txt, tarefa_id="nl")
        except Exception as _e:
            print(f"⚠️ notificar: {_e}")
    except Exception as e:
        print(f"⚠️ salvar resultado: {e}")


def processar_mensagem_natural(mensagem: str) -> dict:
    """Processa mensagem em linguagem natural e retorna ação recomendada."""
    
    intent = _pre_deterministica(mensagem) or detectar_intencao(mensagem)
    
    if not intent or intent.get("confidence", 0) < 0.6:
        return {
            "acao": "conversa_normal",
            "dados": {"mensagem": mensagem}
        }
    
    intent_type = intent.get("intent")
    params = intent.get("params", {})
    
    # Mapear intenções para ações
    if intent_type == "criar_codigo":
        objetivo = mensagem  # verbatim: preserva caminho e conteúdo exatos
        return {
            "acao": "ativar_autonomo",
            "dados": {
                "comando": f"/autonomo {objetivo}",
                "mensagem_original": mensagem
            }
        }
    
    elif intent_type == "pesquisar":
        query = params.get("query", mensagem)
        # Tenta Wikipedia primeiro, depois Brave
        return {
            "acao": "pesquisar_web",
            "dados": {"query": query}
        }
    
    elif intent_type == "calcular":
        expressao = params.get("expressao", mensagem)
        return {
            "acao": "calcular",
            "dados": {"expressao": expressao}
        }
    
    elif intent_type == "traduzir":
        texto = params.get("texto", mensagem)
        idioma = params.get("idioma", "en")
        return {
            "acao": "traduzir",
            "dados": {"texto": texto, "idioma": idioma}
        }
    
    elif intent_type == "executar":
        return {
            "acao": "ativar_autonomo",
            "dados": {
                "comando": f"/autonomo {mensagem}",
                "mensagem_original": mensagem
            }
        }
    
    elif intent_type == "analisar":
        return {
            "acao": "ativar_autonomo",
            "dados": {
                "comando": f"/autonomo analisar {params.get('alvo', mensagem)}",
                "mensagem_original": mensagem
            }
        }
    
    elif intent_type == "gerenciar_git":
        operacao = params.get("operacao", "status")
        return {
            "acao": "executar_plugin",
            "dados": {
                "plugin": "git",
                "comando": f"/git {operacao}"
            }
        }
    
    elif intent_type == "gerenciar_resultado":
        return {"acao":"executar_plugin","dados":{"plugin":"resultado","comando":"/resultado"}}

    elif intent_type == "gerenciar_backup":
        operacao = params.get("operacao") or ("criar" if any(k in mensagem.lower() for k in ("faça","faca","criar","gerar","novo")) else "listar")
        if operacao == "list":
            operacao = "listar"
        return {
            "acao": "executar_plugin",
            "dados": {
                "plugin": "backup",
                "comando": f"/backup {operacao}"
            }
        }
    
    elif intent_type == "gerar_imagem":
        prompt = params.get("prompt", mensagem)
        return {
            "acao": "executar_plugin",
            "dados": {
                "plugin": "imagem",
                "comando": f"/img {prompt}"
            }
        }
    
    elif intent_type == "clima":
        cidade = params.get("cidade", "São Paulo")
        return {
            "acao": "executar_plugin",
            "dados": {
                "plugin": "clima_real",
                "comando": f"/clima {cidade}"
            }
        }
    
    elif intent_type == "lembrete":
        texto = params.get("texto", mensagem)
        tempo = params.get("tempo", "30")
        return {
            "acao": "executar_plugin",
            "dados": {
                "plugin": "lembrete",
                "comando": f"/lembrete {tempo} {texto}"
            }
        }
    
    elif intent_type in ("corrigir_codigo", "atualizar_codigo", "refatorar"):
        return {
            "acao": "ativar_autonomo",
            "dados": {"comando": f"/autonomo {mensagem}", "mensagem_original": mensagem}
        }

    elif intent_type == "gerar_resumo":
        return {
            "acao": "ativar_autonomo",
            "dados": {
                "comando": f"/autonomo resumir {mensagem}",
                "mensagem_original": mensagem
            }
        }
    
    else:
        return {
            "acao": "conversa_normal",
            "dados": {"mensagem": mensagem}
        }

def executar_acao_natural(acao_info: dict) -> str:
    """Executa a ação determinada pelo processador de linguagem natural."""
    
    acao = acao_info.get("acao")
    dados = acao_info.get("dados", {})
    
    if acao == "conversa_normal":
        return None  # Deixa o fluxo normal continuar
    
    elif acao == "ativar_autonomo":
        comando = dados.get("comando")
        msg_original = dados.get("mensagem_original", "")
        
        # Importa e executa o comando autônomo
        import threading
        objetivo = comando.replace("/autonomo ", "")
        def _bg():
            try:
                from agents.react_loop import executar
                _r = executar(objetivo)
                _salvar_resultado_nl(objetivo, _r)
            except Exception as e:
                print(f"⚠️ NL autônomo: {e}")
                _salvar_resultado_nl(objetivo, {"success": False, "erro": str(e)})
        threading.Thread(target=_bg, daemon=True).start()
        return f"🤖 Entendi que você quer: {msg_original}\n\n⏳ Executando em segundo plano. Pergunte o resultado em instantes."
    
    elif acao == "executar_plugin":
        plugin = dados.get("plugin")
        comando = dados.get("comando")
        
        try:
            import importlib
            modulo_plugin = importlib.import_module(f"plugins.plugin_{plugin}")
            if modulo_plugin and hasattr(modulo_plugin, 'handler'):
                # Extrai args do comando
                partes = comando.split()
                cmd = partes[0] if partes else comando
                args = partes[1:] if len(partes) > 1 else []
                
                resultado = modulo_plugin.handler(cmd, args)
                return f"🔌 Executei automaticamente: {comando}\n\n{resultado}"
        except Exception as e:
            return f"❌ Erro ao executar plugin: {e}"
    
    elif acao == "calcular":
        expressao = dados.get("expressao")
        try:
            from plugins.plugin_calculadora import handler
            resultado = handler("/calc", [expressao])
            return resultado
        except Exception as e:
            return f"❌ Erro no cálculo: {e}"
    
    elif acao == "traduzir":
        texto = dados.get("texto")
        idioma = dados.get("idioma", "en")
        try:
            from plugins.plugin_tradutor_real import handler
            resultado = handler("/traduzir", [texto, "auto", idioma])
            return resultado
        except Exception as e:
            return f"❌ Erro na tradução: {e}"
    
    elif acao == "pesquisar_web":
        query = dados.get("query")
        try:
            from plugins.plugin_pesquisa_wikipedia import handler
            resultado = handler("/wiki", [query])
            return f"🔍 Pesquisei sobre: {query}\n\n{resultado}"
        except Exception as e:
            return f"❌ Erro na pesquisa: {e}"
    
    return None

if __name__ == "__main__":
    testes = [
        "crie um jogo da velha em Python",
        "pesquise sobre Python asyncio",
        "quanto é 15 * 7 + 3",
        "traduza hello world para português",
        "qual a previsão do tempo em São Paulo"
    ]
    
    for teste in testes:
        print(f"\n{'='*60}")
        print(f"Mensagem: {teste}")
        acao = processar_mensagem_natural(teste)
        print(f"Ação: {json.dumps(acao, indent=2, ensure_ascii=False)}")


def _extrair_nome_arquivo(objetivo: str, caminho_projeto: str = None) -> str:
    """Extrai o nome do arquivo alvo do objetivo, incluindo extensão.
    Prioridade: arquivo explícito com extensão > função/classe > inferência por conteúdo > fallback.
    """
    import re
    objetivo_lower = objetivo.lower()

    # 1. Procura menção explícita de arquivo COM extensão
    padroes_arquivo = [
        r'(?:arquivo|file)\s+(?:chamado|chamada)?\s*([a-zA-Z0-9_]+\.[a-zA-Z0-9]+)',
        r'([a-zA-Z0-9_]+\.[a-zA-Z0-9]+)\s+(?:arquivo|file)',
        r'(?:no|na|do|da|o|a)\s+([a-zA-Z0-9_]+\.[a-zA-Z0-9]+)',
        r'([a-zA-Z0-9_]+\.(?:py|gd|lua|js|ts|txt|bat|json|md|html|css|sh))',
    ]
    for padrao in padroes_arquivo:
        m = re.search(padrao, objetivo_lower)
        if m:
            return m.group(1)

    # 2. Procura nome de função/classe (sem extensão ainda)
    nome_base = None
    padroes_func = [
        r'(?:função|funcao|function)\s+(?:chamada|chamado)?\s*([a-zA-Z0-9_]+)',
        r'(?:classe|class)\s+(?:chamada|chamado)?\s*([a-zA-Z0-9_]+)',
    ]
    for padrao in padroes_func:
        m = re.search(padrao, objetivo_lower)
        if m:
            nome = m.group(1)
            if nome not in ["python", "gdscript", "lua", "que", "para"]:
                nome_base = nome
                break

    # 3. Detecta extensão pelo tipo de conteúdo esperado
    extensao = _inferir_extensao(objetivo, caminho_projeto)

    if nome_base:
        return nome_base + extensao

    # 4. Fallback: primeiras palavras do objetivo
    palavras = re.findall(r'[a-zA-Z0-9_]+', objetivo_lower)
    if palavras:
        nome = "_".join(palavras[:3])[:30]
        return nome + extensao

    return "solucao_gerada" + extensao

def _inferir_extensao(objetivo: str, caminho_projeto: str = None) -> str:
    """Infere a extensão do arquivo pelo contexto da mensagem ou caminho do projeto."""
    obj_lower = objetivo.lower()
    cam_lower = str(caminho_projeto or "").lower()

    # Por caminho do projeto
    if ".gd" in cam_lower or "godot" in cam_lower:
        return ".gd"
    if ".lua" in cam_lower or "roblox" in cam_lower:
        return ".lua"

    # Por palavras-chave na mensagem
    if any(p in obj_lower for p in ["gdscript", "godot"]):
        return ".gd"
    if any(p in obj_lower for p in ["lua", "roblox"]):
        return ".lua"
    if any(p in obj_lower for p in ["javascript", "js", "node"]):
        return ".js"
    if any(p in obj_lower for p in ["typescript", "ts"]):
        return ".ts"
    if any(p in obj_lower for p in ["json"]):
        return ".json"
    if any(p in obj_lower for p in ["markdown", "md", "readme"]):
        return ".md"
    if any(p in obj_lower for p in ["html", "página", "pagina", "web"]):
        return ".html"
    if any(p in obj_lower for p in ["css", "estilo", "style"]):
        return ".css"
    if any(p in obj_lower for p in ["batch", "bat", "script windows", "cmd"]):
        return ".bat"
    if any(p in obj_lower for p in ["shell", "bash", "sh", "script linux"]):
        return ".sh"
    if any(p in obj_lower for p in ["texto", "txt", "nota", "log"]):
        return ".txt"
    if any(p in obj_lower for p in ["python", "script", "função", "funcao", "classe", "def", "import"]):
        return ".py"

    # Padrão
    return ".py"


def _detectar_projeto_alvo(objetivo: str, caminho_sugerido: str = None) -> str:
    """Detecta o caminho do projeto com base na mensagem ou no último usado."""
    import json, re
    from pathlib import Path
    
    # 1. Se foi passado explicitamente, usa ele
    if caminho_sugerido:
        return str(Path(caminho_sugerido).expanduser())
    
    # 2. Tenta carregar configuração
    config_path = Path(__file__).parent.parent / "data" / "ultimo_projeto.json"
    apelidos = {}
    ultimo = "~/Projetos/geral"
    if config_path.exists():
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                cfg = json.load(f)
                apelidos = cfg.get("apelidos", {})
                ultimo = cfg.get("ultimo_projeto", ultimo)
        except Exception:
            pass
    
    # 3. Procura apelidos na mensagem do usuário
    obj_lower = objetivo.lower()
    for nome, caminho in apelidos.items():
        if nome in obj_lower:
            # Salva como novo último projeto
            cfg["ultimo_projeto"] = caminho
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(cfg, f)
            return str(Path(caminho).expanduser())
    
    # 4. Fallback: usa o último projeto salvo
    return str(Path(ultimo).expanduser())


def executar_tarefa_inteligente(objetivo: str, caminho_projeto: str = None, max_tentativas: int = 5) -> dict:
    caminho_projeto = _detectar_projeto_alvo(objetivo, caminho_projeto)
    _rag = RAGLocal()
    _rag.indexar_diretorio(caminho_projeto)  # Indexa/atualiza o projeto
    from core.kael_vision import ler_projeto_inteligente
    from core.autoavaliador import avaliar_e_corrigir
    from core.notificador import enviar_notificacao_conclusao
    from pathlib import Path
    import subprocess, json, urllib.request, difflib, difflib

    NL = chr(10)
    FENCE = chr(96) * 3
    estado = {"feedback": ""}

    # Detecta linguagem alvo pelo objetivo e caminho
    linguagem_alvo = "python"
    _ext_check = _inferir_extensao(str(objetivo), caminho_projeto)
    _nome_check = _extrair_nome_arquivo(str(objetivo), caminho_projeto)
    if "." in _nome_check:
        _ext_check = "." + _nome_check.rsplit(".", 1)[-1].lower()
    if _ext_check in [".txt", ".md", ".json", ".bat", ".sh"]:
        linguagem_alvo = _ext_check.lstrip(".")
    _obj = str(objetivo).lower()
    _cam = str(caminho_projeto or "").lower()
    if "gdscript" in _obj or "godot" in _obj or "godot" in _cam or ".gd" in _cam:
        linguagem_alvo = "gdscript"
    elif "lua" in _obj or "roblox" in _obj or "roblox" in _cam or ".lua" in _cam:
        linguagem_alvo = "lua"


    print("🤖 Kael: " + str(objetivo))
    contexto = {}
    if caminho_projeto:
        projeto = ler_projeto_inteligente(caminho_projeto, max_arquivos=5)
        if projeto.get("sucesso"):
            contexto = projeto.get("conteudos", {})
            print("✅ Contexto: " + str(projeto.get("arquivos_lidos", 0)) + " arquivos relevantes")
        else:
            print("ℹ️ Projeto vazio ou sem código. Kael vai criar do zero.")

    # Modo edição: se for correção e o arquivo existir, carrega conteúdo atual
    _codigo_atual = ""
    _alvo_nome = _extrair_nome_arquivo(objetivo, caminho_projeto)
    if caminho_projeto and any(k in str(objetivo).lower() for k in ["corrija","corrigir","refatore","adicione","arrume","conserte","melhore","otimize","atualize"]):
        try:
            _p = Path(caminho_projeto).expanduser() / _alvo_nome
            if _p.exists():
                _codigo_atual = _p.read_text(encoding="utf-8")[:2000]
                print("✏️ Modo edição: carregado " + _alvo_nome)
        except Exception as e:
            print("⚠️ edição: " + str(e))

    def extrair_codigo(texto):
        import re
        # Tenta encontrar qualquer bloco de código (python, txt, json, etc.)
        match = re.search(r'```(?:\w+)?\s*\n(.*?)\n?```', texto, re.DOTALL)
        if match:
            return match.group(1).strip()
        # Fallback: se não houver fence, retorna o texto inteiro
        return texto.strip()

    def gerar_solucao():
        try:
            from core.kael_sleep import garantir_motor
            garantir_motor()
        except Exception as e:
            print("⚠️ motor: " + str(e))
        # Busca memórias recentes para contexto
        contexto_memoria = ""
        try:
            from core.kael_memory import memory
            _mems = memory.get_recent_short_term(limit=10)
            def _mlang(t):
                t = t.lower()
                if "gdscript" in t or "godot" in t: return "gdscript"
                if "lua" in t or "roblox" in t: return "lua"
                return "python"
            _rel = [m for m in _mems if _mlang(m['context']) == linguagem_alvo][:3]
            if _rel:
                contexto_memoria = NL + NL + "Historico (referencia, NAO reproduza):" + NL
                for i, mem in enumerate(_rel, 1):
                    contexto_memoria += str(i) + ". " + mem['context'][:60] + NL
                print("📚 " + str(len(_rel)) + " memórias da mesma linguagem no contexto")
        except Exception as e:
            print("⚠️ Erro ao buscar memórias: " + str(e))
        # Busca semântica no projeto via RAG
        _resultados_rag = _rag.buscar(objetivo, top_k=3)
        if _resultados_rag:
            _contexto_rag = "\n\n📚 Trechos relevantes do projeto:\n"
            for _r in _resultados_rag:
                _contexto_rag += f"\n--- {_r['caminho'].split('/')[-1]} ---\n{_r['conteudo'][:500]}\n"
            contexto_memoria += _contexto_rag
            print(f"🔍 RAG: {len(_resultados_rag)} trechos relevantes encontrados")
        if _codigo_atual:
            contexto_memoria = ""


        _fence_lang = {"python": "python", "gdscript": "gdscript", "lua": "lua"}.get(linguagem_alvo, "")
        _regras = {
            "python": "Python: use indentacao de 4 espacos. Funcoes com 'def nome(args):'.",
            "txt": "Texto puro: dentro do bloco, escreva APENAS o texto solicitado, sem codigo Python, sem explicacoes fora do bloco.",
            "md": "Markdown: dentro do bloco, escreva APENAS o conteudo em Markdown, sem explicacoes fora do bloco.",
            "json": "JSON: dentro do bloco, escreva APENAS um JSON valido, sem texto fora das chaves, sem explicacoes.",
            "bat": "Batch Windows: dentro do bloco, escreva APENAS comandos .bat validos, sem explicacoes fora.",
            "sh": "Shell script: dentro do bloco, escreva APENAS comandos bash validos, sem explicacoes fora.",
            "gdscript": "GDScript: use indentacao como Python. Funcoes com 'func nome(args):'. PROIBIDO usar chaves, 'end' ou 'function'.",
            "lua": "Lua: use 'function nome(args)' e feche com 'end'. Cada function precisa de um end.",
        }.get(linguagem_alvo, "")
        sistema = ("Voce e Kael, engenheiro de software. Responda SOMENTE com codigo valido dentro de um bloco "
                   + FENCE + _fence_lang + ". Sem explicacoes, sem texto fora do bloco. " + _regras
                   + " Seja conciso. Gere APENAS o solicitado, sem funcoes/classes extras.")
        usuario = "Objetivo: " + str(objetivo) + NL + contexto_memoria
        if contexto and not _codigo_atual:
            partes = []
            for nome, txt in list(contexto.items())[:3]:
                partes.append("# " + str(nome) + NL + str(txt)[:700])
            usuario += NL + "Contexto do projeto:" + NL + (NL * 2).join(partes) + NL
        if _codigo_atual:
            usuario += NL + "Codigo atual do arquivo. APLIQUE a mudanca pedida no Objetivo e devolva o arquivo COMPLETO modificado. NAO devolva identico:" + NL + _codigo_atual + NL
            usuario += NL + "SUA UNICA TAREFA: " + str(objetivo) + ". Nao adicione funcoes/classes extras." + NL
        if estado["feedback"]:
            usuario += (NL + "Sua tentativa anterior foi REPROVADA: " + estado["feedback"]
                        + NL + "Corrija esse problema e reenvie apenas o codigo.")

        # Reflexão: varia estratégia e temperatura a cada tentativa
        estado["tentativa"] = estado.get("tentativa", 0) + 1
        _t = estado["tentativa"]
        _temps = [0.2, 0.5, 0.8, 1.0, 0.6]
        _temp = _temps[(_t - 1) % len(_temps)]
        if _t > 1:
            _estrategias = [
                "Reescreva a funcao alvo do zero aplicando a mudanca.",
                "Adicione verificacoes explicitas (isinstance/try/raise) no inicio da funcao.",
                "Devolva o arquivo completo com a correcao aplicada.",
                "Tente uma estrutura diferente que cumpra o objetivo.",
            ]
            usuario += NL + "NOVA TENTATIVA " + str(_t) + ": " + _estrategias[(_t - 2) % len(_estrategias)] + NL
            if estado.get("ultimo_codigo"):
                usuario += "Seu codigo anterior (falhou):" + NL + estado["ultimo_codigo"][:800] + NL
            if "valida" in estado["feedback"].lower():
                usuario += "Dica: use isinstance(x,(int,float)) e raise TypeError." + NL
        payload = json.dumps({
            "messages": [{"role": "system", "content": sistema},
                         {"role": "user", "content": usuario}],
            "max_tokens": 512, "temperature": _temp, "stream": False}).encode("utf-8")
        try:
            req = urllib.request.Request("http://127.0.0.1:8080/v1/chat/completions",
                                         data=payload,
                                         headers={"Content-Type": "application/json"})
            r = json.loads(urllib.request.urlopen(req, timeout=180).read().decode("utf-8"))
            bruto = r["choices"][0]["message"]["content"]
        except Exception as e:
            estado["feedback"] = "falha de conexao: " + str(e)
            print("⚠️ LLM: " + str(e))
            return ""
        return extrair_codigo(bruto)

    def avaliar_qualidade(codigo):
        """Avalia a qualidade do código gerado, suportando Python, GDScript e Lua."""
        if not codigo or len(codigo.strip()) < 10:
            estado["feedback"] = "resposta sem código utilizável (veio texto/explicação)"
            print("⚠️ " + estado["feedback"])
            return 3.0

        # Detecta a linguagem pelo caminho do projeto ou conteúdo
        estado["ultimo_codigo"] = codigo
        if _codigo_atual and codigo.strip() == _codigo_atual.strip():
            estado["feedback"] = "modo edição: código devolvido idêntico, nenhuma mudança aplicada"
            print("⚠️ " + estado["feedback"])
            return 4.0
        if _codigo_atual:
            _objl = str(objetivo).lower()
            _faltas = []
            if ("valid" in _objl or "numero" in _objl or "número" in _objl) and not any(t in codigo for t in ["isinstance","try","raise","TypeError","ValueError","assert"]):
                _faltas.append("validação de tipo (isinstance/try/raise)")
            if ("trat" in _objl or "erro" in _objl or "exce" in _objl) and not any(t in codigo for t in ["try","except","raise"]):
                _faltas.append("tratamento de erro (try/except)")
            if _faltas:
                estado["feedback"] = "modo edição: faltou aplicar: " + ", ".join(_faltas)
                print("⚠️ " + estado["feedback"])
                return 4.0
        linguagem = linguagem_alvo

        # Valida Python
        if linguagem == "python":
            if "def " in codigo or "import " in codigo or "class " in codigo:
                try:
                    import ast
                    ast.parse(codigo)
                    # Teste funcional em sandbox (executa isolado)
                    import sys as _sys, tempfile as _tf
                    try:
                        with _tf.TemporaryDirectory() as _td:
                            _r = subprocess.run([_sys.executable, "-c", codigo], cwd=_td,
                                                capture_output=True, text=True, timeout=8)
                        if _r.returncode != 0:
                            _err = (_r.stderr or "").strip()
                            if "ModuleNotFoundError" not in _err and "ImportError" not in _err:
                                estado["feedback"] = "execução falhou: " + (_err.splitlines()[-1] if _err else "erro")
                                print("⚠️ " + estado["feedback"])
                                return 5.0
                    except subprocess.TimeoutExpired:
                        estado["feedback"] = "execução travou (timeout)"
                        print("⚠️ " + estado["feedback"])
                        return 5.0
                    except Exception:
                        pass

                    nota = 8.0
                    if "return" in codigo:
                        nota += 0.5
                    if "def " in codigo or "class " in codigo:
                        nota += 0.5
                    estado["feedback"] = ""
                    return min(nota, 10.0)
                except SyntaxError as e:
                    estado["feedback"] = f"erro de sintaxe Python na linha {e.lineno}: {e.msg}"
                    print("⚠️ " + estado["feedback"])
                    return 4.0

        # Valida GDScript
        elif linguagem == "gdscript":
            tem_estrutura = any(x in codigo for x in ["func ", "extends ", "class_name ", "var ", "@export"])
            if not tem_estrutura:
                estado["feedback"] = "código GDScript sem estrutura reconhecível (func, extends, var)"
                return 6.0
            
            # GDScript NÃO usa chaves para blocos (usa indentação como Python)
            if "{" in codigo or "}" in codigo:
                estado["feedback"] = "GDScript inválido: usa chaves { } para blocos. GDScript usa INDENTAÇÃO (como Python), não chaves!"
                print("⚠️ " + estado["feedback"])
                return 4.0
            
            if "def " in codigo or "-> None" in codigo:
                estado["feedback"] = "GDScript contaminado com Python (def/None). Use 'func' e 'void'."
                print("⚠️ " + estado["feedback"])
                return 4.0
            # GDScript não usa 'end' para fechar blocos
            if codigo.count("end") > codigo.count("func "):
                estado["feedback"] = "GDScript inválido: tem 'end' desnecessário. GDScript usa indentação, não 'end'!"
                print("⚠️ " + estado["feedback"])
                return 4.0
            
            # Detecta funções duplicadas
            import re
            funcs = re.findall(r'func\s+(\w+)\s*\(', codigo)
            if len(funcs) != len(set(funcs)):
                estado["feedback"] = "código GDScript tem funções duplicadas"
                print("⚠️ " + estado["feedback"])
                return 5.0
            
            # Verifica se as funções têm ':' no final da declaração
            linhas_func = [l for l in codigo.split("\n") if l.strip().startswith("func ")]
            for linha in linhas_func:
                if not linha.rstrip().endswith(":"):
                    estado["feedback"] = "GDScript inválido: declaração de func deve terminar com ':'"
                    print("⚠️ " + estado["feedback"])
                    return 4.0
            
            nota = 8.0
            if "return" in codigo:
                nota += 0.5
            if "func " in codigo:
                nota += 0.5
            estado["feedback"] = ""
            return min(nota, 10.0)

        # Valida Lua
        elif linguagem == "lua":
            tem_estrutura = any(x in codigo for x in ["function ", "local ", "end"])
            if tem_estrutura:
                funcs = codigo.count("function ")
                ends = codigo.count("end")
                if funcs != ends:
                    estado["feedback"] = f"código Lua desbalanceado: {funcs} function(s) mas {ends} end(s)"
                    print("⚠️ " + estado["feedback"])
                    return 5.0
                nota = 8.0
                if "return" in codigo:
                    nota += 0.5
                if "function " in codigo:
                    nota += 0.5
                estado["feedback"] = ""
                return min(nota, 10.0)
            else:
                estado["feedback"] = "código Lua sem estrutura reconhecível"
                return 6.0


        # Valida arquivos de texto puro (txt, md, json, bat, sh)
        elif linguagem in ["txt", "md", "json", "bat", "sh"]:
            if len(codigo.strip()) < 5:
                estado["feedback"] = "conteúdo muito curto"
                return 4.0
            
            # Validação específica por tipo
            if linguagem == "json":
                import json as _json
                try:
                    _json.loads(codigo)
                    estado["feedback"] = ""
                    return 9.0
                except _json.JSONDecodeError as e:
                    estado["feedback"] = f"JSON inválido: {e}"
                    print("⚠️ " + estado["feedback"])
                    return 5.0
            
            elif linguagem == "bat":
                # Batch deve ter comandos básicos
                if any(cmd in codigo.lower() for cmd in ["echo", "set", "pause", "if", "for", "goto"]):
                    estado["feedback"] = ""
                    return 8.5
                else:
                    estado["feedback"] = "arquivo .bat sem comandos reconhecíveis"
                    return 6.0
            
            elif linguagem == "sh":
                # Shell deve ter comandos
                if any(cmd in codigo for cmd in ["echo", "if", "for", "while", "grep", "awk", "sed"]):
                    estado["feedback"] = ""
                    return 8.5
                else:
                    estado["feedback"] = "arquivo .sh sem comandos reconhecíveis"
                    return 6.0
            
            else:  # txt, md
                # Texto puro: aceita qualquer conteúdo não-vazio
                estado["feedback"] = ""
                return 9.0

        # Fallback
        estado["feedback"] = "código sem estrutura reconhecível"
        return 6.0

    print("⚙️ Gerando e autoavaliando...")
    resultado = avaliar_e_corrigir(gerar_solucao, avaliar_qualidade,
                                   max_tentativas=max_tentativas, nota_minima=8.0)

    arquivo_salvo = None
    commit_ok = False
    if resultado["sucesso"] and caminho_projeto:
        try:
            base = Path(caminho_projeto).expanduser().resolve()
            arq = base / _extrair_nome_arquivo(objetivo, caminho_projeto)
            if arq.exists():
                import shutil as _sh
                _sh.copy2(arq, str(arq) + ".bak")
                        # === ROLLBACK POR REGRESSÃO (Comparação por Similaridade) ===
            if _codigo_atual and Path(str(arq) + ".bak").exists():
                try:
                    _novo_codigo = resultado["resultado"]
                    _similaridade = difflib.SequenceMatcher(None, _codigo_atual, _novo_codigo).ratio()
                    if _similaridade < 0.7:
                        print(f"⚠️ REGRESSÃO: similaridade {_similaridade:.0%} < 70%. Restaurando backup.")
                        import shutil as _sh
                        _sh.copy2(str(arq) + ".bak", arq)
                        resultado["resultado"] = arq.read_text(encoding="utf-8")
                    else:
                        print(f"✅ Similaridade {_similaridade:.0%} — alteração aceita.")
                except Exception as e:
                    print(f"⚠️ Erro no rollback: {e}")
            # ==================================================================
            
            arq.write_text(resultado["resultado"], encoding="utf-8")
            arquivo_salvo = str(arq)
            subprocess.run(["git", "-C", str(base), "add", arq.name], capture_output=True)
            rc = subprocess.run(["git", "-C", str(base), "commit", "-m", "Kael: " + str(objetivo)[:70]],
                                capture_output=True, text=True)
            commit_ok = (rc.returncode == 0)
            print("✅ salvo: " + arq.name + (" | commit ok" if commit_ok else " | sem commit"))
        except Exception as e:
            print("⚠️ salvar/commit: " + str(e))

    if resultado["sucesso"]:
        msg = ("Tarefa concluida com nota " + format(resultado["nota"], ".1f") + " em "
               + str(resultado["tentativas"]) + " tentativa(s).")
        if arquivo_salvo:
            msg += " Arquivo " + Path(arquivo_salvo).name + " salvo."
    else:
        msg = ("Nao alcancei a nota minima. Ultima nota " + format(resultado["nota"], ".1f")
               + ". " + estado["feedback"])

    enviar_notificacao_conclusao(msg, tarefa_id="tarefa_inteligente")
    
    # === SALVAMENTO AUTOMÁTICO NA MEMÓRIA ===
    try:
        from core.kael_memory import memory
        from datetime import datetime
        if resultado.get("sucesso"):
            memory.add_short_term(
                context=objetivo,
                task_type="tarefa_inteligente",
                result=str(resultado.get("resultado", ""))[:500],
                metadata={
                    "nota": resultado.get("nota"),
                    "tentativas": resultado.get("tentativas"),
                    "arquivo": resultado.get("arquivo_salvo"),
                    "timestamp": datetime.now().isoformat()
                }
            )
    except Exception as _mem_err:
        print(f"⚠️ memória: {_mem_err}")
    # ========================================

    return {"sucesso": resultado["sucesso"], "resultado": resultado["resultado"],
            "nota": resultado["nota"], "tentativas": resultado["tentativas"],
            "arquivo_salvo": arquivo_salvo, "commit": commit_ok}
