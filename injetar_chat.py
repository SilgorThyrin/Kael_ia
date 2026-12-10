from pathlib import Path
import subprocess

p = Path("routes/chat_routes.py")
code = p.read_text(encoding="utf-8")

# A função que vamos injetar no topo do arquivo (após os imports)
nova_funcao_detecao = '''
def _eh_intencao_de_codigo(mensagem: str) -> bool:
    """Verifica se a mensagem pede para escrever, corrigir ou criar código."""
    msg_lower = mensagem.lower()
    palavras_chave = ["crie", "criar", "corrija", "corrigir", "implemente", "implementar", 
                      "adicione", "adicinar", "funcao", "função", "classe", "script", "codigo", "código"]
    return any(palavra in msg_lower for palavra in palavras_chave)

def _tarefa_de_codigo_bg(mensagem: str, projeto_path: str):
    """Wrapper para rodar a tarefa inteligente em background sem travar o chat."""
    try:
        from core.natural_language_executor import executar_tarefa_inteligente
        executar_tarefa_inteligente(objetivo=mensagem, caminho_projeto=projeto_path)
    except Exception as e:
        print(f"⚠️ Erro na tarefa de código em background: {e}")

'''

# Insere a função após os imports (procurando o primeiro 'def ' ou 'app = ')
if "_eh_intencao_de_codigo" not in code:
    linhas = code.split('\n')
    idx_injecao = 0
    for i, linha in enumerate(linhas):
        if linha.startswith('def ') or linha.startswith('app = ') or linha.startswith('@app.'):
            idx_injecao = i
            break
    
    # Insere a função
    linhas.insert(idx_injecao, nova_funcao_detecao.strip())
    code = '\n'.join(linhas)
    print("✅ Funções de detecção e background adicionadas ao topo.")

# Agora, modificamos o ponto de decisão do chat para usar a nova lógica
# Procuramos o bloco onde ele decide rodar em background
antigo_dispatch = '''            _th_react.Thread(target=_trab_react_bg, args=(user_message,), daemon=True).start()
            _ack = '🤖 Comecei a executar em segundo plano. Quando terminar, pergunte qual o resultado.''''

novo_dispatch = '''            # NOVO: Se for intenção de código, usa o loop inteligente com autoavaliação e commit
            if _eh_intencao_de_codigo(user_message):
                # Tenta pegar o projeto ativo do contexto, ou usa um padrão
                projeto_ativo = ctx.get("projeto_atual") or ctx.get("projeto") or "~/Projetos/Ecos_de_Aethelgard"
                _th_react.Thread(target=_tarefa_de_codigo_bg, args=(user_message, projeto_ativo), daemon=True).start()
                _ack = '🤖 Entendi que é uma tarefa de código. Comecei a trabalhar em segundo plano com autoavaliação. Você será notificado por voz e no chat quando o commit estiver pronto.'
            else:
                # Fluxo original para outras tarefas em background
                _th_react.Thread(target=_trab_react_bg, args=(user_message,), daemon=True).start()
                _ack = '🤖 Comecei a executar em segundo plano. Quando terminar, pergunte qual o resultado.' '''

if antigo_dispatch in code:
    code = code.replace(antigo_dispatch, novo_dispatch)
    print("✅ Lógica de roteamento de código integrada ao chat!")
else:
    print("⚠️ Não encontrei o ponto exato do dispatch. Verifique manualmente.")

p.write_text(code, encoding="utf-8")

# 3. Valida a compilação
r = subprocess.run(["python3", "-m", "py_compile", "routes/chat_routes.py"], capture_output=True, text=True)
if r.returncode == 0:
    print("✅ routes/chat_routes.py compilado com sucesso!")
else:
    print(f"❌ Erro de compilação:\n{r.stderr}")
