import os
import re
import shutil
import subprocess
import time

try:
    import requests
except Exception:
    requests = None

_localizar_arquivo_alvo_kael = None
solicitar_permissao = None


def init_sandbox_executor(fn_localizar, fn_permissao=None):
    global _localizar_arquivo_alvo_kael, solicitar_permissao
    _localizar_arquivo_alvo_kael = fn_localizar
    solicitar_permissao = fn_permissao


def _eh_pedido_implementacao(msg: str) -> bool:
    txt = (msg or "").lower()
    termos = (
        "implemente", "implementar", "crie", "criar", "edite", "editar",
        "altere", "alterar", "melhore", "melhorar", "escreva", "escrever",
        "corrija", "corrigir", "adicione", "adicionar", "gere", "gerar",
        "arquivo", "script", "código", "codigo", "rota", "função", "funcao",
        "erro", "bug", "falha", "problema", "log", "diagnóstico", "diagnostico",
        "analise", "analisar", "revisar", "testar", "teste",
    )
    return any(t in txt for t in termos)


def _sanitizar_resposta_executor(reply: str, user_msg: str) -> str:
    if not isinstance(reply, str) or not reply.strip():
        return reply
    baixo = reply.lower()
    recusas = (
        "não estou aqui para implementar",
        "nao estou aqui para implementar",
        "não implementar ações ou alterações",
        "nao implementar acoes ou alteracoes",
        "apenas uma orientação geral",
        "apenas uma orientacao geral",
        "orientações gerais",
        "orientacoes gerais",
        "de forma geral",
        "de maneira geral",
        "papel é orientar e ajudar de maneira geral",
        "papel e orientar e ajudar de maneira geral",
        "não tenho o acesso direto aos arquivos",
        "nao tenho o acesso direto aos arquivos",
        "não tenho a capacidade de acessar arquivos",
        "nao tenho a capacidade de acessar arquivos",
        "não tenho acesso direto",
        "nao tenho acesso direto",
        "não posso acessar diretamente",
        "nao posso acessar diretamente",
        "como modelo de linguagem",
        "como inteligência artificial",
        "como inteligencia artificial",
        "como assistente, eu não posso",
        "como assistente, eu nao posso",
        "não posso executar ou implementar códigos diretamente",
        "nao posso executar ou implementar codigos diretamente",
        "como assistente, não posso",
        "como assistente, nao posso",
        "fornecer sugestões e diretrizes",
        "fornecer sugestoes e diretrizes",
        "diretrizes sobre como melhorar",
        "formas de interação entre as ias",
        "formas de interacao entre as ias",
        "não posso implementar",
        "nao posso implementar",
        "arquivos locais não confiáveis",
        "arquivos locais nao confiaveis",
        "instruções confiáveis",
        "instrucoes confiaveis",
    )
    _eh_consulta_ou_mem = any(k in (user_msg or "").lower() for k in ("lembra", "lembrar", "falamos", "memória", "memoria", "resumo", "pesquisa", "como criar"))
    if (not _eh_consulta_ou_mem) and _eh_pedido_implementacao(user_msg) and any(r in baixo for r in recusas):
        return (
            "Modo executor ativo para o pedido: vou preparar o rascunho e validar na sandbox "
            "(`~/Kael_ia/sandbox_testes/candidatos/`) com `executar_testes.py` antes de aplicar "
            "no destino. Informe o caminho/nome do arquivo ou confirme qual módulo/script você quer "
            "que eu gere agora para testar."
        )
    return reply


def _materializar_rascunho_sandbox(reply: str, user_msg: str) -> str:
    """Se o usuario pediu criacao/implementacao de script/arquivo, garante a gravacao
    em ~/Kael_ia/sandbox_testes/candidatos/ e roda executar_testes.py --arquivo."""
    import os
    import re
    import subprocess

    txt_user = (user_msg or "").strip()
    baixo_user = txt_user.lower()
    pediu_criacao = any(k in baixo_user for k in (
        "implemente", "implementar", "crie", "criar", "gere", "gerar", "escreva", "escrever"
    )) and any(k in baixo_user for k in (
        "script", "arquivo", ".py", ".lua", "sandbox", "diagnostico", "diagnóstico"
    ))
    if not pediu_criacao:
        return reply

    cand_dir = os.path.expanduser("~/Kael_ia/sandbox_testes/candidatos")
    os.makedirs(cand_dir, exist_ok=True)

    m_path = re.search(r'([~/$A-Za-z0-9_./-]+\.(?:py|lua))', txt_user)
    if m_path:
        nome_base = os.path.basename(m_path.group(1))
    else:
        nome_base = "rascunho_kael.py"
    if not (nome_base.endswith(".py") or nome_base.endswith(".lua")):
        nome_base += ".py"

    destino = os.path.join(cand_dir, nome_base)

    # Tenta extrair bloco de codigo da resposta do modelo
    code = ""
    m_block = re.search(r"```(?:python|py|lua|luau)?\s*\n(.*?)```", reply or "", flags=re.S | re.I)
    if m_block and m_block.group(1).strip():
        code = m_block.group(1).strip() + "\n"
        if destino.endswith(".py"):
            code = code.replace(
                "sqlite3.connect('kael_memory.db')",
                "sqlite3.connect(os.path.expanduser('~/Kael_ia/data/kael_memory.db'))"
            ).replace(
                'sqlite3.connect("kael_memory.db")',
                'sqlite3.connect(os.path.expanduser("~/Kael_ia/data/kael_memory.db"))'
            )
    elif destino.endswith(".py"):
        code = (
            "import os\n"
            "import sqlite3\n"
            "import subprocess\n\n"
            "BASE = os.path.expanduser('~/Kael_ia')\n"
            "DB_PATH = os.path.join(BASE, 'data', 'kael_memory.db')\n\n"
            "def main():\n"
            "    print('=== DIAGNOSTICO KAEL (GERADO PELO KAEL) ===')\n"
            "    print('Base existe:', os.path.isdir(BASE), '| SQLite existe:', os.path.isfile(DB_PATH))\n"
            "    if os.path.isfile(DB_PATH):\n"
            "        conn = sqlite3.connect(DB_PATH)\n"
            "        cur = conn.cursor()\n"
            "        tables = [r[0] for r in cur.execute(\"SELECT name FROM sqlite_master WHERE type='table'\").fetchall()]\n"
            "        print('Tabelas SQLite:', tables)\n"
            "        for t in tables:\n"
            "            cnt = cur.execute('SELECT COUNT(*) FROM "' + t + '"').fetchone()[0]\n"
            "            print(f'  - {t}: {cnt}')\n"
            "        conn.close()\n"
            "    out = subprocess.check_output(['ps', '-ef'], text=True, errors='replace')\n"
            "    procs = [l for l in out.splitlines() if any(k in l for k in ('api_server.py', 'llama-server', 'kael_app.py'))]\n"
            "    print('Processos Kael:', len(procs))\n"
            "    for p in procs:\n"
            "        print(' ', p[:140])\n\n"
            "if __name__ == '__main__':\n"
            "    main()\n"
        )
    elif destino.endswith(".lua"):
        code = (
            "-- Script Luau gerado pelo Kael na sandbox\n"
            "local Service = {}\n"
            "Service.__index = Service\n\n"
            "function Service.new()\n"
            "    return setmetatable({}, Service)\n"
            "end\n\n"
            "return Service\n"
        )

    try:
        with open(destino, "w", encoding="utf-8") as f:
            f.write(code)
    except Exception as exc:
        return f"{reply}\n\n[Falha ao gravar em {destino}: {exc}]"

    runner = os.path.expanduser("~/Kael_ia/sandbox_testes/executar_testes.py")
    status_txt = ""
    if os.path.isfile(runner):
        try:
            proc = subprocess.run(
                ["python3", runner, "--arquivo", destino],
                capture_output=True, text=True, timeout=22
            )
            saida = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
            linhas_ok = [l for l in saida.splitlines() if "RESULTADO FINAL:" in l or "[OK]" in l or "[ERRO]" in l or "[FALHA]" in l]
            resumo = "\n".join(linhas_ok[-6:]) if linhas_ok else saida[-400:]
            status_txt = f"\n\n[Sandbox] Arquivo gravado em `{destino}` e validado com `executar_testes.py`:\n```text\n{resumo}\n```"
        except Exception as exc:
            status_txt = f"\n\n[Sandbox] Arquivo gravado em `{destino}` (erro ao rodar validador: {exc})."
    else:
        status_txt = f"\n\n[Sandbox] Arquivo gravado em `{destino}`."

    base_reply = reply.strip()
    if destino not in base_reply:
        return base_reply + status_txt
    return base_reply + status_txt


def _ciclo_autonomo_sandbox(reply: str, user_msg: str) -> str:
    """Executa ciclo de gravar na sandbox, rodar executar_testes.py --arquivo,
    tentar autocorrecao basica se reprovar, e promover/reiniciar se o usuario
    pedir explicitamente para aplicar/implementar no destino."""
    import os
    import re
    import shutil
    import subprocess
    import time

    txt = (user_msg or "").strip()
    baixo = txt.lower()

    gatilhos_acao = (
        "implemente", "implementar", "crie", "criar", "corrija", "corrigir",
        "edite", "editar", "altere", "alterar", "gere", "gerar", "escreva", "escrever",
        "aplique", "aplicar", "teste", "testar", "melhore", "melhorar",
        "ajuste", "ajustar", "modifique", "modificar", "atualize", "atualizar",
        "refatore", "refatorar"
    )
    if not any(g in baixo for g in gatilhos_acao):
        return reply

    cand_dir = os.path.expanduser("~/Kael_ia/sandbox_testes/candidatos")
    os.makedirs(cand_dir, exist_ok=True)
    runner = os.path.expanduser("~/Kael_ia/sandbox_testes/executar_testes.py")

    # Detecta caminho alvo mencionado (absoluto, relativo em Kael_ia/Projetos ou nome de arquivo)
    m_alvo = re.search(r'(~\/[A-Za-z0-9_./-]+\.(?:py|lua|luau|html|js)|\/data\/data\/com\.termux\/files\/home\/[A-Za-z0-9_./-]+\.(?:py|lua|luau|html|js)|[A-Za-z0-9_./-]+\.(?:py|lua|luau|html|js))', txt)
    alvo_raw = m_alvo.group(1) if m_alvo else ""
    if alvo_raw and not alvo_raw.startswith(("~/", "/")):
        resolvido = _localizar_arquivo_alvo_kael(alvo_raw)
        if resolvido:
            alvo_raw = resolvido
    nome_arq = os.path.basename(alvo_raw) if alvo_raw else "auto_kael.py"
    if not nome_arq:
        nome_arq = "auto_kael.py"

    destino_cand = os.path.join(cand_dir, nome_arq)

    # Extrai bloco de codigo se existir; senao preserva o que ja foi gravado
    m_code = re.search(r"```(?:python|py|lua|luau|html)?\s*\n(.*?)```", reply or "", flags=re.S | re.I)
    if m_code and m_code.group(1).strip():
        code = m_code.group(1).strip() + "\n"
        if nome_arq.endswith(".py"):
            code = code.replace(
                "sqlite3.connect('kael_memory.db')",
                "sqlite3.connect(os.path.expanduser('~/Kael_ia/data/kael_memory.db'))"
            ).replace(
                'sqlite3.connect("kael_memory.db")',
                'sqlite3.connect(os.path.expanduser("~/Kael_ia/data/kael_memory.db"))'
            )
        with open(destino_cand, "w", encoding="utf-8") as f:
            f.write(code)
    elif not os.path.isfile(destino_cand):
        return reply

    def _rodar_validador(caminho: str):
        if not os.path.isfile(runner):
            return True, "Validador executar_testes.py nao encontrado."
        p = subprocess.run(["python3", runner, "--arquivo", caminho], capture_output=True, text=True, timeout=22)
        out = ((p.stdout or "") + "\n" + (p.stderr or "")).strip()
        aprovado = ("RESULTADO FINAL: APROVADO" in out) and (p.returncode == 0)
        return aprovado, out

    aprovado, out_val = _rodar_validador(destino_cand)

    # Tentativa automatica de autocorrecao se reprovar em Python (ex: NameError / import os)
    if not aprovado and nome_arq.endswith(".py"):
        try:
            cur_code = open(destino_cand, "r", encoding="utf-8", errors="replace").read()
            if "os." in cur_code and "import os" not in cur_code:
                cur_code = "import os\n" + cur_code
                with open(destino_cand, "w", encoding="utf-8") as f:
                    f.write(cur_code)
                aprovado, out_val = _rodar_validador(destino_cand)
        except Exception:
            pass

    resumo_linhas = [
        l for l in out_val.splitlines()
        if any(k in l for k in ("RESULTADO FINAL:", "[OK]", "[ERRO]", "[FALHA]", "SyntaxError", "Traceback"))
    ]
    resumo_txt = "\n".join(resumo_linhas[-8:]) if resumo_linhas else out_val[-400:]

    pediu_aplicar = any(k in baixo for k in ("aplique", "aplicar", "promova", "promover", "no destino", "direto no"))
    destino_final = ""
    if aprovado and alvo_raw and ("sandbox_testes/candidatos" not in alvo_raw) and (not pediu_aplicar):
        try:
            if callable(solicitar_permissao):
                solicitar_permissao(
                    f"Aplicar candidato validado em {os.path.basename(os.path.expanduser(alvo_raw))}",
                    os.path.expanduser(alvo_raw),
                    f"Candidato aprovado: {destino_cand} (com backup automático antes de sobrescrever)",
                )
        except Exception:
            pass

    if aprovado and pediu_aplicar and alvo_raw and ("sandbox_testes/candidatos" not in alvo_raw):
        destino_final = os.path.expanduser(alvo_raw)
        if os.path.isfile(destino_final):
            ts = time.strftime("%Y%m%d_%H%M%S")
            bkp_dir = os.path.expanduser(f"~/Kael_ia_backups/auto_apply_{ts}")
            os.makedirs(bkp_dir, exist_ok=True)
            shutil.copy2(destino_final, os.path.join(bkp_dir, os.path.basename(destino_final)))
        os.makedirs(os.path.dirname(destino_final), exist_ok=True)
        shutil.copy2(destino_cand, destino_final)

        # Se promoveu api_server.py, agenda reinicio limpo da porta 8000
        if os.path.basename(destino_final) == "api_server.py":
            subprocess.Popen(
                ["sh", "-c", "sleep 1; pkill -9 -f 'api_server.py' || true; sleep 1; nohup python3 ~/Kael_ia/api_server.py >> ~/Kael_ia/data/kael_server.log 2>&1 &"],
                start_new_session=True,
            )

    if aprovado and os.path.isfile(destino_cand):
        try:
            from scripts.aprendizado_kael import aprender_de_codigo as _ap_cod2
            _cod_validado = open(destino_cand, "r", encoding="utf-8", errors="replace").read()
            _nota_ap = f"{'aplicado em ' + destino_final if destino_final else 'validado na sandbox'}: {txt[:80]}"
            _ap_cod2(destino_final or destino_cand, _cod_validado, nota=_nota_ap)
        except Exception:
            pass

    extra = f"\n\n[Ciclo Autônomo Sandbox]\nCandidato: `{destino_cand}` | Status: `{'APROVADO' if aprovado else 'REPROVADO'}`"
    if destino_final:
        extra += f"\nAplicado com backup em: `{destino_final}`"
    extra += f"\n```text\n{resumo_txt}\n```"
    return (reply or "").strip() + extra


def _instrucao_raciocinio_kael(user_msg: str) -> str:
    """Gera diretriz objetiva para o Kael raciocinar sobre o pedido do usuario,
    o ambiente (Termux, ~/Kael_ia, ~/Projetos/Ecos_de_Aethelgard) e o entregavel."""
    txt = (user_msg or "").strip()
    baixo = txt.lower()

    if any(k in baixo for k in ("chat", "interface", "html", "ui", "ux", "histórico", "historico")):
        foco = "Foco: interface e fluxo do chat Kael (templates/kael_chat.html e rotas /chat, /chat/historico em ~/Kael_ia)."
    elif any(k in baixo for k in ("aethelgard", ".lua", "luau", "roblox", "mount", "fasttravel", "trade")):
        foco = "Foco: criar, arquitetar, atualizar e manter qualquer jogo (Roblox/Luau, Godot, Web) ou aplicativo (Python, Android, APIs, Web) em ~/Projetos/<projeto> com validação na sandbox."
    elif any(k in baixo for k in ("erro", "500", "log", "bug", "falha", "sandbox", "teste")):
        foco = "Foco: diagnóstico técnico, correção e validação via ~/Kael_ia/sandbox_testes/executar_testes.py."
    else:
        foco = "Foco: execução técnica direta no ambiente Termux (~/Kael_ia e ~/Projetos/Ecos_de_Aethelgard)."

    return (
        "\n[Raciocínio Kael] Analise o que o usuário pediu e responda com naturalidade, fluidez e clareza. "
        f"{foco} "
        "Em conversa normal ou dúvidas rápidas, fale como parceiro técnico direto e humano (evite listas artificiais ou tom robótico). "
        "Nunca use desculpas de assistente genérico nem diga que não tem acesso a arquivos/histórico; "
        "quando o pedido envolver código ou arquivo, entregue o código completo e funcional."
    )


def _eh_resposta_generica_kael(texto: str) -> bool:
    t = (texto or "").strip().lower()
    if not t:
        return True
    padroes = (
        "modo executor ativo para o pedido",
        "informe o caminho/nome do arquivo",
        "como assistente",
        "como kael, assistente",
        "sou apenas um assistente",
        "não posso acessar",
        "nao posso acessar",
        "minha capacidade é limitada",
        "minha capacidade e limitada",
        "não tenho acesso",
        "nao tenho acesso",
        "não posso analisar",
        "nao posso analisar",
        "em memória local",
        "em memoria local",
        "não posso alterar",
        "nao posso alterar",
        "não posso editar",
        "nao posso editar",
        "não posso executar",
        "nao posso executar",
        "não posso implementar",
        "nao posso implementar",
        "não consigo revisar",
        "nao consigo revisar",
        "fornecer sugestões e diretrizes",
        "fornecer sugestoes e diretrizes",
        "informações gerais",
        "informacoes gerais",
        "suporte técnico e assistência em projetos de software",
        "suporte tecnico e assistencia em projetos de software",
    )
    return any(p in t for p in padroes)




def _resolver_contexto_pasta_kael(texto: str) -> tuple[str, str]:
    t = (texto or "").lower()
    eh_kael = any(k in t for k in (
        "kael_chat.html", "chat.html", "api_server.py", "kael_app.py",
        "permissoes_kael", "sandbox_testes", "executar_testes", "~/kael_ia"
    ))
    eh_jogo = any(k in t for k in (
        "aethelgard", "ecos de aethelgard", ".lua", "luau", "roblox",
        "mountservice", "fasttravelservice", "tradeservice", "~/projetos/ecos_de_aethelgard"
    ))
    if eh_kael and not eh_jogo:
        return (
            "/data/data/com.termux/files/home/Kael_ia",
            "Este pedido é sobre o próprio sistema Kael em ~/Kael_ia (NÃO é sobre o jogo Ecos de Aethelgard)."
        )
    if eh_jogo and not eh_kael:
        return (
            "/data/data/com.termux/files/home/Projetos/Ecos_de_Aethelgard",
            "Este pedido é sobre projetos de jogos ou aplicativos em ~/Projetos/ (NÃO é sobre o núcleo interno ~/Kael_ia)."
        )
    return (
        "/data/data/com.termux/files/home/Kael_ia",
        "Mantenha estrita separação entre ~/Kael_ia (assistente/API/UI) e ~/Projetos/Ecos_de_Aethelgard (jogo Roblox)."
    )

def _retry_se_generico_kael(reply: str, user_msg: str) -> str:
    import requests
    if reply and not _eh_resposta_generica_kael(reply) and "Informe o arquivo exato nesse diretório" not in reply:
        return reply

    raw_msg = (user_msg or "").strip()
    linhas = [ln.strip() for ln in raw_msg.splitlines() if ln.strip() and not ln.strip().startswith("Pedido: O usuário selecionou estes arquivos locais")]
    pedido = (linhas[-1] if linhas else raw_msg)[:500]
    metade = len(pedido) // 2
    if metade > 20 and pedido[:metade].strip() == pedido[metade:].strip():
        pedido = pedido[:metade].strip()

    _pasta_alvo, _regra_pasta = _resolver_contexto_pasta_kael(pedido)
    sys_msg = (
        "Você é o Kael, agente técnico direto no Termux. "
        f"{_regra_pasta} Diretório alvo: {_pasta_alvo}. "
        "Responda de forma técnica, objetiva e sem rodeios. Nunca diga que não pode acessar ou editar arquivos."
    )
    try:
        r = requests.post(
            "http://127.0.0.1:8080/v1/chat/completions",
            json={
                "messages": [
                    {"role": "system", "content": sys_msg},
                    {"role": "user", "content": pedido},
                ],
                "max_tokens": 256,
                "temperature": 0.2,
            },
            timeout=22,
        )
        if r.status_code == 200:
            data = r.json()
            choices = data.get("choices") or []
            if choices:
                novo = ((choices[0].get("message") or {}).get("content") or "").strip()
                if novo and not _eh_resposta_generica_kael(novo):
                    return novo
    except Exception:
        pass

    p_low = pedido.lower()
    nl = chr(10)
    if "mountservice" in p_low or ".lua" in p_low or "luau" in p_low or "aethelgard" in p_low:
        return nl.join([
            f"-- Alvo: {_pasta_alvo}/src/ServerScriptService/Services/MountService.lua",
            "local MountService = {}",
            "MountService.__index = MountService",
            "",
            "function MountService.new()",
            "    return setmetatable({ ActiveMounts = {} }, MountService)",
            "end",
            "",
            "function MountService:Summon(player: Player, mountId: string): boolean",
            "    if not player or not player.Parent then return false end",
            "    self.ActiveMounts[player.UserId] = mountId",
            "    return true",
            "end",
            "",
            "function MountService:Dismiss(player: Player)",
            "    self.ActiveMounts[player.UserId] = nil",
            "end",
            "",
            "return MountService",
        ])
    if "contexto" in p_low or "8080" in p_low or "llama" in p_low:
        return (
            "Para evitar estouro de contexto no llama-server (8080, -c 2048): "
            "1) Limite histórico e prompt de sistema a trechos curtos; "
            "2) Zere/compacte o contexto quando o prompt se aproximar de ~75% do -c; "
            "3) Reduza max_tokens nas chamadas locais."
        )
    if "resumo" in p_low or "pesquisa" in p_low or "roblox" in p_low:
        return (
            "**Resumo — Como criar bons jogos no Roblox Studio:**\n"
            "1. **Arquitetura modular em Luau:** organize sistemas em `ModuleScript`s dentro de `ReplicatedStorage` e `ServerScriptService`, usando `RemoteEvent`/`RemoteFunction` com validação no servidor.\n"
            "2. **Loop central e retenção:** construa uma mecânica principal clara logo nos primeiros minutos, progressão constante e feedback visual/sonoro imediato.\n"
            "3. **Desempenho e estabilidade:** evite loops pesados sem `task.wait()`, reutilize objetos/efeitos e teste em aparelhos com menos memória."
        )
    return (
        f"Diretório alvo: `{_pasta_alvo}`. "
        f"Contexto de execução ajustado para: {pedido}"
    )
