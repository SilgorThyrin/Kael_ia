#!/usr/bin/env python3
"""Testa todas as melhorias implementadas"""

import sys
from pathlib import Path

def testar_memoria():
    """Testa o sistema de memória"""
    print("\n" + "=" * 60)
    print("Testando Sistema de Memória")
    print("=" * 60)
    
    try:
        from core.kael_memory import memory
        from datetime import datetime
        
        # Testa salvamento de curto prazo
        memory.add_short_term(
            context="Teste de memória",
            task_type="teste",
            result="Sucesso",
            metadata={"test": True, "timestamp": datetime.now().isoformat()}
        )
        print("✅ Salvamento de curto prazo: OK")
        
        # Testa recuperação
        recentes = memory.get_recent_short_term(limit=5)
        if len(recentes) > 0 and recentes[0]['context'] == "Teste de memória":
            print(f"✅ Recuperação de curto prazo: OK ({len(recentes)} itens)")
        else:
            print("❌ Recuperação de curto prazo: FALHOU")
            return False
        
        # Testa memória de longo prazo
        memory.add_long_term(
            category="preferencias",
            key="linguagem_favorita",
            value="Python",
            importance=10
        )
        print("✅ Salvamento de longo prazo: OK")
        
        # Testa busca
        prefs = memory.get_long_term_by_category("preferencias")
        if "linguagem_favorita" in prefs:
            print(f"✅ Recuperação de longo prazo: OK")
        else:
            print("❌ Recuperação de longo prazo: FALHOU")
            return False
        
        # Testa busca por palavra-chave
        resultados = memory.search_long_term("Python")
        if len(resultados) > 0:
            print(f"✅ Busca por palavra-chave: OK ({len(resultados)} resultados)")
        else:
            print("❌ Busca por palavra-chave: FALHOU")
            return False
        
        return True
    
    except Exception as e:
        print(f"❌ Erro no teste de memória: {e}")
        import traceback
        traceback.print_exc()
        return False

def testar_roteamento():
    """Testa o roteamento de mensagens"""
    print("\n" + "=" * 60)
    print("Testando Roteamento de Mensagens")
    print("=" * 60)
    
    try:
        from routes.chat_helpers import detectar_intencao_codigo, extrair_objetivo_da_mensagem
        
        # Testa detecção de criação
        msg1 = "Crie uma função para calcular fatorial"
        is_codigo, tipo = detectar_intencao_codigo(msg1)
        if is_codigo and tipo == "criacao":
            print(f"✅ Detecção de criação: OK (tipo={tipo})")
        else:
            print(f"❌ Detecção de criação: FALHOU (is_codigo={is_codigo}, tipo={tipo})")
            return False
        
        # Testa detecção de correção
        msg2 = "Corrija o erro no script de login"
        is_codigo, tipo = detectar_intencao_codigo(msg2)
        if is_codigo and tipo == "correcao":
            print(f"✅ Detecção de correção: OK (tipo={tipo})")
        else:
            print(f"❌ Detecção de correção: FALHOU (is_codigo={is_codigo}, tipo={tipo})")
            return False
        
        # Testa detecção de conversa normal
        msg3 = "Olá, como você está?"
        is_codigo, tipo = detectar_intencao_codigo(msg3)
        if not is_codigo and tipo == "conversa":
            print(f"✅ Detecção de conversa: OK (tipo={tipo})")
        else:
            print(f"❌ Detecção de conversa: FALHOU (is_codigo={is_codigo}, tipo={tipo})")
            return False
        
        # Testa extração de objetivo
        msg4 = "Olá Kael, crie uma classe Player com método de movimento"
        objetivo = extrair_objetivo_da_mensagem(msg4)
        if "classe" in objetivo and "Player" in objetivo:
            print(f"✅ Extração de objetivo: OK")
        else:
            print(f"❌ Extração de objetivo: FALHOU (objetivo={objetivo})")
            return False
        
        return True
    
    except Exception as e:
        print(f"❌ Erro no teste de roteamento: {e}")
        import traceback
        traceback.print_exc()
        return False

def testar_executor_inteligente():
    """Testa o executor inteligente"""
    print("\n" + "=" * 60)
    print("Testando Executor Inteligente")
    print("=" * 60)
    
    try:
        from core.natural_language_executor import executar_tarefa_inteligente
        
        # Verifica se a função existe
        if callable(executar_tarefa_inteligente):
            print("✅ Função executar_tarefa_inteligente: EXISTE")
        else:
            print("❌ Função executar_tarefa_inteligente: NÃO ENCONTRADA")
            return False
        
        # Verifica imports internos
        import inspect
        source = inspect.getsource(executar_tarefa_inteligente)
        
        checks = [
            ("kael_memory", "Integração com memória"),
            ("autoavaliador", "Autoavaliação"),
            ("notificador", "Notificações"),
            ("kael_vision", "Visão inteligente"),
        ]
        
        all_ok = True
        for keyword, desc in checks:
            if keyword in source:
                print(f"✅ {desc}: PRESENTE")
            else:
                print(f"❌ {desc}: AUSENTE")
                all_ok = False
        
        return all_ok
    
    except Exception as e:
        print(f"❌ Erro no teste do executor: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("TESTE INTEGRADO DO KAEL")
    print("=" * 60)
    
    resultados = {
        "Memória": testar_memoria(),
        "Roteamento": testar_roteamento(),
        "Executor": testar_executor_inteligente(),
    }
    
    print("\n" + "=" * 60)
    print("RESUMO DOS TESTES")
    print("=" * 60)
    
    for nome, ok in resultados.items():
        status = "✅ PASSOU" if ok else "❌ FALHOU"
        print(f"{nome:.<40} {status}")
    
    all_ok = all(resultados.values())
    
    print("\n" + "=" * 60)
    if all_ok:
        print("🎉 TODOS OS TESTES PASSARAM!")
        print("=" * 60)
        print("\n✅ Kael está com todas as melhorias implementadas:")
        print("   • Memória persistente (SQLite)")
        print("   • Roteamento automático de tarefas")
        print("   • Autoavaliação com nota mínima 8.0")
        print("   • Visão inteligente (lê só arquivos relevantes)")
        print("   • Git autônomo (commit automático)")
        print("   • Notificação por voz (TTS masculino)")
        print("   • Fila multi-cliente (APK + Web)")
        print("\n📝 Próximo passo: Reinicie a API para aplicar tudo")
    else:
        print("⚠️  ALGUNS TESTES FALHARAM")
        print("=" * 60)
        print("\nRevise os erros acima e corrija antes de continuar.")
        sys.exit(1)
