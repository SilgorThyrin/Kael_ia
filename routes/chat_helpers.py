"""Funções auxiliares para roteamento de mensagens"""
import re
from typing import Optional, Tuple

def detectar_intencao_codigo(mensagem: str) -> Tuple[bool, str]:
    """
    Detecta se a mensagem é uma intenção de criação/correção de código.
    Agora suporta: sistemas, métodos, lógica, componentes, engines, etc.
    """
    mensagem_lower = mensagem.lower()
    
    # Ações de desenvolvimento
    acoes = r'\b(crie|criar|implemente|implementar|faça|fazer|adicione|adicionar|inclua|incluir|corrija|corrigir|conserte|consertar|arrume|arrumar|repare|reparar|refatore|refatorar|otimize|otimizar|desenvolva|desenvolver)\b'
    
    # Artefatos de código e sistemas
    artefatos = r'\b(função|funcao|classe|script|arquivo|código|codigo|sistema|método|metodo|lógica|logica|comportamento|regra|componente|módulo|modulo|api|endpoint|banco|tabela|plugin)\b'
    
    # Engines e linguagens
    tech = r'\b(python|gdscript|lua|godot|roblox|django|flask|javascript|html|css)\b'
    
    # Padrão 1: Ação + Artefato (ex: "crie um sistema", "implemente uma função")
    if re.search(f"{acoes}.*{artefatos}", mensagem_lower):
        if any(x in mensagem_lower for x in ['corrija', 'corrigir', 'conserte', 'arrume', 'repare', 'refatore', 'bug', 'erro']):
            return True, "correcao"
        return True, "criacao"
        
    # Padrão 2: Artefato + Ação (ex: "o script precisa ser criado")
    if re.search(f"{artefatos}.*{acoes}", mensagem_lower):
        return True, "criacao"
        
    # Padrão 3: Ação + Tecnologia (ex: "crie algo em python", "faça um script godot")
    if re.search(f"{acoes}.*{tech}", mensagem_lower):
        return True, "criacao"
        
    # Padrão 4: Correção explícita de algo
    if re.search(r'\b(erro|bug|problema|falha|quebrado)\b.*\b(em|no|na|do|da)\b', mensagem_lower):
        return True, "correcao"
        
    return False, "conversa"

def extrair_objetivo_da_mensagem(mensagem: str) -> str:
    """Extrai o objetivo principal da mensagem (remove saudações e limita a 200 chars)."""
    mensagem_limpa = mensagem.strip()
    mensagem_limpa = re.sub(r'^(olá|oi|hey|kael)[\s,.!]*', '', mensagem_limpa, flags=re.IGNORECASE)
    return mensagem_limpa.strip()[:200]


# === Interpretador de código no chat ===
def detectar_pedido_execucao(mensagem):
    """Detecta se a mensagem pede para executar/testar código."""
    import re
    msg_lower = mensagem.lower()
    padroes = [
        r"(?:rode|execute|teste|avalie|validar)\s+este\s+c[oó]digo",
        r"(?:rode|execute|teste)\s+a\s+(?:fun[çc][aã]o|classe|script)",
        r"o\s+que\s+este\s+c[oó]digo\s+(?:imprime|retorna|faz)",
        r"qual\s+(?:o\s+)?resultado\s+(?:deste|do)\s+c[oó]digo",
    ]
    for padrao in padroes:
        if re.search(padrao, msg_lower):
            return True
    return False

def extrair_codigo_da_mensagem(mensagem):
    """Extrai bloco de código markdown da mensagem."""
    import re
    fence = chr(96) * 3
    padrao = fence + r"(?:python|py|gdscript|lua)?\s*\n?(.*?)" + fence
    m = re.search(padrao, mensagem, re.DOTALL)
    return m.group(1).strip() if m else None

def executar_pedido(mensagem):
    """Executa o código extraído e retorna resposta para o chat."""
    from core.code_interpreter import executar_codigo
    codigo = extrair_codigo_da_mensagem(mensagem)
    if not codigo:
        return None
    r = executar_codigo(codigo, timeout=10)
    if r["sucesso"]:
        out = r["stdout"].strip() or "(sem saída)"
        fence = chr(96) * 3
        return "✅ Código executado com sucesso.\n" + fence + "\n" + out + "\n" + fence
    return "❌ Erro na execução:\n" + chr(96)*3 + "\n" + r["stderr"] + "\n" + chr(96)*3
