from core.kael_memory import registrar_acao
import re, sys, os, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.kael_vision import ler_projeto
from core.api_caller import chamar_llm
from skills.kael_executor import escrever_arquivo

REGISTRO = {"nome": "Correção Autônoma", "versao": "5.0-FINAL", "descricao": "Versão definitiva", "comandos": ["/corrigir_visual"], "autor": "Kael"}
METADATA = REGISTRO

def extrair_codigo(resposta: str) -> str:
    match = re.search(r'```[a-zA-Z]*\n(.*?)```', resposta, re.DOTALL)
    if match:
        return match.group(1).strip()
    return resposta.strip().strip('`').strip()

def handler(comando: str, args: list) -> str:
    if len(args) < 2: return "❌ Uso: /corrigir_visual <caminho> <descrição>"
    caminho, reclamacao = args[0], " ".join(args[1:])
    projeto = ler_projeto(caminho)
    if not projeto.get("sucesso"): return f"❌ Erro: {projeto.get('mensagem')}"

    caminho_alvo = Path(projeto["caminho"]).resolve()
    prompt = f"Corrija '{Path(caminho_alvo).name}' para: {reclamacao}\nConteúdo atual:\n{projeto['conteudo']}\nRetorne APENAS o código, sem explicações."
    
    try:
        resp = chamar_llm([{"role": "system", "content": "Você é um assistente de código. Retorne APENAS o código final, sem markdown."}, {"role": "user", "content": prompt}], max_tokens=2000, temperature=0.1)
        codigo = extrair_codigo(resp)
        if len(codigo) < 10: return f"❌ Falha: {resp[:100]}"
        
        res = escrever_arquivo(caminho=str(caminho_alvo), conteudo=codigo)
        if res.get("sucesso"):
            git_dir = str(caminho_alvo.parent)
            git_status = "Sem .git"
            if os.path.exists(os.path.join(git_dir, ".git")):
                subprocess.run(["git", "-C", git_dir, "config", "user.email", "kael@local"], capture_output=True)
                subprocess.run(["git", "-C", git_dir, "config", "user.name", "Kael"], capture_output=True)
                subprocess.run(["git", "-C", git_dir, "add", "-A"], capture_output=True)
                r = subprocess.run(["git", "-C", git_dir, "commit", "-m", f"fix: {caminho_alvo.name}"], capture_output=True)
                git_status = "OK" if r.returncode == 0 else "Falha"
            registrar_acao(comando, str(caminho_alvo), reclamacao, "Corrigido com sucesso", True)
            return f"✅ Corrigido!\n👁️ Arquivo: {caminho_alvo.name}\n🔒 Git: {git_status}\n🧠 Memória: Ação registrada."
        registrar_acao(comando, str(caminho_alvo), reclamacao, str(res), False)
        return f"❌ Erro ao salvar: {res}"
    except Exception as e:
        return f"❌ Erro: {e}"
