#!/usr/bin/env python3
"""Instala o roteamento automático de tarefas no chat"""

import os
import sys
from pathlib import Path
import shutil

def criar_helpers():
    """Cria o módulo routes/chat_helpers.py"""
    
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
        r'\\b(crie?|criar|implemente?|implementar|faça?|fazer)\\b.*\\b(função|funcao|classe|script|arquivo|código|codigo)\\b',
        r'\\b(função|funcao|classe|script|arquivo|código|codigo)\\b.*\\b(crie?|criar|implemente?|implementar)\\b',
    ]
    
    # Padrões de correção
    padroes_correcao = [
        r'\\b(corrija?|corrigir|conserta?|consertar|arruma?|arrumar|repare?|reparar)\\b',
        r'\\b(erro|bug|problema|falha)\\b.*\\b(em|no|na)\\b',
    ]
    
    # Padrões de adição
    padroes_adicao = [
        r'\\b(adicione?|adicionar|inclua?|incluir|ponha?|pôr)\\b.*\\b(em|no|na)\\b',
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
    mensagem_limpa = re.sub(r'^(olá|oi|hey|kael)[\\s,.!]*', '', mensagem_limpa, flags=re.IGNORECASE)
    mensagem_limpa = mensagem_limpa.strip()
    
    # Limita tamanho
    return mensagem_limpa[:200]
'''
    
    # Cria o diretório routes se não existir
    Path('routes').mkdir(exist_ok=True)
    
    # Escreve o arquivo
    with open('routes/chat_helpers.py', 'w', encoding='utf-8') as f:
        f.write(codigo)
    
    print("✅ Módulo routes/chat_helpers.py criado com sucesso!")
    return True

def integrar_roteamento():
    """Integra o roteamento no chat_routes.py"""
    
    chat_path = Path('routes/chat_routes.py')
    if not chat_path.exists():
        print(f"❌ Arquivo {chat_path} não encontrado!")
        return False
    
    # Backup
    backup_path = chat_path.with_suffix('.py.backup-roteamento')
    backup_path.write_text(chat_path.read_text(encoding='utf-8'), encoding='utf-8')
    print(f"📦 Backup criado: {backup_path.name}")
    
    # Lê o conteúdo
    content = chat_path.read_text(encoding='utf-8')
    
    # Adiciona import no topo
    if 'from routes.chat_helpers import' not in content:
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if line.startswith('from core.'):
                lines.insert(i, "from routes.chat_helpers import detectar_intencao_codigo, extrair_objetivo_da_mensagem")
                lines.insert(i + 1, "from core.natural_language_executor import executar_tarefa_inteligente")
                break
        content = '\n'.join(lines)
    
    # Adiciona lógica de roteamento
    # Procura pela função que processa mensagens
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
    
    if 'ROTEAMENTO AUTOMÁTICO' not in content:
        # Procura onde user_message é extraído
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if 'user_message = data.get("message"' in line:
                # Insere após extrair a mensagem
                lines.insert(i + 1, roteamento_code)
                break
        content = '\n'.join(lines)
    
    # Salva
    chat_path.write_text(content, encoding='utf-8')
    print("✅ Roteamento integrado no chat_routes.py!")
    
    # Valida sintaxe
    import subprocess
    result = subprocess.run(
        ['python3', '-m', 'py_compile', str(chat_path)],
        capture_output=True,
        text=True
    )
    
    if result.returncode != 0:
        print(f"❌ Erro de sintaxe: {result.stderr}")
        # Restaura backup
        chat_path.write_text(backup_path.read_text(encoding='utf-8'), encoding='utf-8')
        return False
    
    return True

if __name__ == '__main__':
    print("=" * 60)
    print("Instalando Roteamento Automático no Chat")
    print("=" * 60)
    
    success = True
    
    if not criar_helpers():
        success = False
    
    if not integrar_roteamento():
        success = False
    
    if success:
        print("\n✅ Roteamento automático instalado com sucesso!")
        print("\nPróximos passos:")
        print("1. Reinicie a API: pkill -9 -f api_server.py && nohup python3 kael_app.py start &")
        print("2. Teste: curl -X POST http://127.0.0.1:8000/chat -d '{\"message\":\"Crie uma função soma\"}'")
    else:
        print("\n❌ Falha na instalação. Verifique os erros acima.")
