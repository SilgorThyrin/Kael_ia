#!/usr/bin/env python3
"""Implementa roteamento automático de tarefas no chat"""
import shutil
from pathlib import Path
import subprocess
import json
from datetime import datetime

def backup_chat_routes():
    """Cria backup do chat_routes.py"""
    chat_path = Path("routes/chat_routes.py")
    backup_path = Path("routes/chat_routes.py.backup-roteamento")
    shutil.copy2(chat_path, backup_path)
    print(f"✅ Backup criado: {backup_path.name}")
    return backup_path

def criar_funcoes_auxiliares():
    """Cria funções auxiliares para detecção de intenção"""
    codigo = '''"""Funções auxiliares para roteamento de mensagens"""
import re
from typing import Optional, Tuple

def detectar_intencao_codigo(mensagem: str) -> Tuple[bool, str]:
    """
    Detecta se a mensagem é uma intenção de criação/correção de código.
    
    Returns:
        Tuple[bool, str]: (é_intencao_código, tipo_de_tarefa)
    """
    mensagem_lower = mensagem.lower()
    
    # Padrões de criação
    padroes_criacao = [
        r'\b(crie?|criar|implemente?|implementar|faça?|fazer)\b.*\b(função|funcao|classe|script|arquivo|código|codigo)\b',
        r'\b(função|funcao|classe|script|arquivo|código|codigo)\b.*\b(crie?|criar|implemente?|implementar)\b',
    ]
    
    # Padrões de correção
    padroes_correcao = [
        r'\b(corrija?|corrigir|conserta?|consertar|arruma?|arrumar|repare?|reparar)\b',
        r'\b(erro|bug|problema|falha)\b.*\b(em|no|na)\b',
    ]
    
    # Padrões de adição
    padroes_adicao = [
        r'\b(adicione?|adicionar|inclua?|incluir|ponha?|pôr)\b.*\b(em|no|na)\b',
    ]
    
    # Verifica criação
    for padrao in padroes_criacao:
        if re.search(padrao, mensagem_lower):
            return True, "criacao"
    
    # Verifica correção
    for padrao in padroes_correcao:
        if re.search(padrao, mensagem_lower):
            return True, "correcao"
    
    # Verifica adição
    for padrao in padroes_adicao:
        if re.search(padrao, mensagem_lower):
            return True, "adicao"
    
    return False, "conversa"

def extrair_objetivo_da_mensagem(mensagem: str) -> str:
    """
    Extrai o objetivo principal da mensagem para usar como parâmetro.
    
    Args:
        mensagem: Mensagem do usuário
    
    Returns:
        Objetivo extraído (primeiros 200 caracteres)
    """
    # Remove saudações comuns
    mensagem_limpa = mensagem.strip()
    mensagem_limpa = re.sub(r'^(olá|oi|hey|kael)[\s,.!]*', '', mensagem_limpa, flags=re.IGNORECASE)
    mensagem_limpa = mensagem_limpa.strip()
    
    # Limita tamanho
    return mensagem_limpa[:200]
'''
    
    output_path = Path("routes/chat_helpers.py")
    output_path.write_text(codigo, encoding='utf-8')
    
    # Valida sintaxe
    result = subprocess.run(
        ['python3', '-m', 'py_compile', str(output_path)],
        capture_output=True,
        text=True
    )
    
    if result.returncode != 0:
        print(f"❌ Erro de sintaxe em chat_helpers.py:")
        print(result.stderr)
        output_path.unlink()
        return False
    
    print("✅ Funções auxiliares criadas: routes/chat_helpers.py")
    return True

def integrar_roteamento():
    """Integra roteamento no chat_routes.py"""
    chat_path = Path("routes/chat_routes.py")
    backup_path = Path("routes/chat_routes.py.backup-roteamento")
    
    # Lê o conteúdo
    content = chat_path.read_text(encoding='utf-8')
    
    # Adiciona import no topo
    if "from routes.chat_helpers import" not in content:
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if line.startswith('from core.'):
                lines.insert(i, "from routes.chat_helpers import detectar_intencao_codigo, extrair_objetivo_da_mensagem")
                lines.insert(i + 1, "from core.natural_language_executor import executar_tarefa_inteligente")
                break
        content = '\n'.join(lines)
    
    # Adiciona lógica de roteamento antes do processamento padrão
    roteamento_code = '''
    # === ROTEAMENTO AUTOMÁTICO DE TAREFAS ===
    is_codigo, tipo_tarefa = detectar_intencao_codigo(user_message)
    
    if is_codigo:
        # É uma tarefa de código - executa em background
        objetivo = extrair_objetivo_da_mensagem(user_message)
        
        # Inicia execução em background
        import threading
        def executar_bg():
            try:
                executar_tarefa_inteligente(objetivo=objetivo)
            except Exception as e:
                print(f"❌ Erro na execução em background: {e}")
        
        thread = threading.Thread(target=executar_bg, daemon=True)
        thread.start()
        
        # Retorna resposta imediata
        resposta = f"🤖 Entendi que você quer criar/corrigir código.\\n\\n**Objetivo:** {objetivo[:100]}\\n\\n⏳ Executando em segundo plano com autoavaliação. Você receberá uma notificação quando terminar."
        
        return jsonify({
            "reply": resposta,
            "response": resposta,
            "background_task": True,
            "task_type": tipo_tarefa
        })
    # === FIM DO ROTEAMENTO ===

'''
    
    # Encontra onde inserir o roteamento
    if "ROTEAMENTO AUTOMÁTICO" not in content:
        # Procura pela função que processa mensagens
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if 'user_message = data.get("message"' in line:
                # Insere após extrair a mensagem
                lines.insert(i + 1, roteamento_code)
                break
        content = '\n'.join(lines)
    
    # Salva o arquivo
    chat_path.write_text(content, encoding='utf-8')
    
    # Valida sintaxe
    result = subprocess.run(
        ['python3', '-m', 'py_compile', str(chat_path)],
        capture_output=True,
        text=True
    )
    
    if result.returncode != 0:
        print(f"❌ Erro de sintaxe após integração:")
        print(result.stderr)
        print("\n🔄 Restaurando backup...")
        shutil.copy2(backup_path, chat_path)
        return False
    
    print("✅ Roteamento integrado no chat_routes.py")
    return True

if __name__ == "__main__":
    print("=" * 60)
    print("Implementando Roteamento Automático no Chat")
    print("=" * 60)
    
    # Backup
    if not backup_chat_routes():
        print("❌ Falha ao criar backup")
        exit(1)
    
    # Cria funções auxiliares
    if not criar_funcoes_auxiliares():
        print("❌ Falha ao criar funções auxiliares")
        exit(1)
    
    # Integra roteamento
    if not integrar_roteamento():
        print("❌ Falha ao integrar roteamento")
        exit(1)
    
    print("\n" + "=" * 60)
    print("✅ Roteamento automático implementado com sucesso!")
    print("=" * 60)
    print("\n📝 Próximo passo: Reinicie a API para aplicar as mudanças")
    print("   cd ~/Kael_ia")
    print("   pkill -9 -f api_server.py")
    print("   pkill -9 -f kael_app.py")
    print("   nohup python3 kael_app.py start > kael.log 2>&1 &")
