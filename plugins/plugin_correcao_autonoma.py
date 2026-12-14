import re
import sys
import os
import subprocess
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.kael_vision import ler_projeto
from core.api_caller import chamar_llm
from skills.kael_executor import escrever_arquivo

# --- Tenta importar a memória de forma resiliente (P0 Fix) ---
MEMORIA_OK = False
try:
    # Tenta nos módulos novos de memória
    from core.unified_memory import add_memory as registrar_acao
    MEMORIA_OK = True
except ImportError:
    try:
        from core.memory import add_memory as registrar_acao
        MEMORIA_OK = True
    except ImportError:
        pass  # Se não achar, segue o jogo sem registrar no DB

REGISTRO = {
    "nome": "Correção Autônoma",
    "versao": "5.1-FINAL",
    "descricao": "Versão definitiva com fix de memória",
    "comandos": ["/corrigir_visual"],
    "autor": "Kael"
}
METADATA = REGISTRO

def extrair_codigo(resposta: str) -> str:
    match = re.search(r'```[a-zA-Z]*\n(.*?)```', resposta, re.DOTALL)
    if match:
        return match.group(1).strip()
    return resposta.strip().strip('`').strip()

def handler(comando: str, args: list) -> str:
    if len(args) < 2:
        return "❌ Uso: /corrigir_visual <caminho> <descrição>"
    
    caminho, reclamacao = args[0], " ".join(args[1:])
    projeto = ler_projeto(caminho)
    if not projeto.get("sucesso"):
        return f"❌ Erro ao ler arquivo: {projeto.get('mensagem')}"

    caminho_alvo = Path(projeto["caminho"]).resolve()
    prompt = (
        f"Corrija o arquivo '{Path(caminho_alvo).name}' para atender a seguinte reclamação: {reclamacao}\n\n"
        f"Conteúdo atual:\n{projeto['conteudo']}\n\n"
        "Retorne APENAS o código final, sem explicações, sem markdown."
    )
    
    try:
        # Chama o LLM para gerar a correção
        resp = chamar_llm([
            {"role": "system", "content": "Você é um assistente de código. Retorne APENAS o código final, sem markdown."},
            {"role": "user", "content": prompt}
        ], max_tokens=2000, temperature=0.1)
        
        codigo = extrair_codigo(resp)
        if len(codigo) < 10:
            return f"❌ Falha na geração do código (muito curto): {resp[:100]}"
        
        # Salva o arquivo
        res = escrever_arquivo(caminho=str(caminho_alvo), conteudo=codigo)
        
        if res.get("sucesso"):
            git_dir = str(caminho_alvo.parent)
            git_status = "Sem .git"
            
            # Se for um repositório git, commita
            if os.path.exists(os.path.join(git_dir, ".git")):
                subprocess.run(["git", "-C", git_dir, "config", "user.email", "kael@local"], capture_output=True)
                subprocess.run(["git", "-C", git_dir, "config", "user.name", "Kael"], capture_output=True)
                subprocess.run(["git", "-C", git_dir, "add", "-A"], capture_output=True)
                r = subprocess.run(["git", "-C", git_dir, "commit", "-m", f"fix: {caminho_alvo.name} via Kael"], capture_output=True)
                git_status = "OK" if r.returncode == 0 else "Falha (nada para commitar)"
            
            # Registra na memória (se disponível)
            msg_sucesso = f"✅ Corrigido!\n👁️ Arquivo: {caminho_alvo.name}\n🔒 Git: {git_status}"
            if MEMORIA_OK:
                try:
                    registrar_acao(f"Corrigido {caminho_alvo.name}", "correcao_autonoma")
                except Exception:
                    pass
            return msg_sucesso
            
        return f"❌ Erro ao salvar arquivo: {res}"
    except Exception as e:
        return f"❌ Erro na execução do plugin: {e}"
