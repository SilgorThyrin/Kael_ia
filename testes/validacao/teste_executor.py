"""Testes do executor sandbox."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from core.executor_sandbox import executar_codigo

def teste_python_valido():
    codigo = "print('Hello, World!')"
    resultado = executar_codigo(codigo)
    assert resultado["sucesso"], f"Falhou: {resultado['erro']}"
    assert "Hello, World!" in resultado["output"]
    print("ok python valido")

def teste_python_com_entrada():
    codigo = "nome = input(); print(f'Olá, {nome}!')"
    resultado = executar_codigo(codigo, entrada="Kael")
    assert resultado["sucesso"], f"Falhou: {resultado['erro']}"
    assert "Olá, Kael!" in resultado["output"]
    print("ok python com entrada")

def teste_python_com_erro():
    codigo = "print(1/0)"
    resultado = executar_codigo(codigo)
    assert not resultado["sucesso"], "Deveria falhar"
    assert "ZeroDivisionError" in resultado["erro"]
    print("ok python com erro capturado")

def teste_python_timeout():
    codigo = "while True: pass"
    resultado = executar_codigo(codigo, timeout=2)
    assert not resultado["sucesso"], "Deveria timeout"
    assert "Timeout" in resultado["erro"]
    print("ok python timeout")

def teste_python_sintaxe_invalida():
    codigo = "def foo(\n    return"
    resultado = executar_codigo(codigo)
    assert not resultado["sucesso"], "Deveria falhar sintaxe"
    assert "SyntaxError" in resultado["erro"]
    print("ok python sintaxe invalida")

def teste_python_caminho_bloqueado():
    codigo = "import os; os.listdir('/system')"
    resultado = executar_codigo(codigo)
    assert not resultado["sucesso"], "Deveria bloquear /system"
    assert "bloqueado" in resultado["erro"]
    print("ok python caminho bloqueado")

if __name__ == "__main__":
    teste_python_valido()
    teste_python_com_entrada()
    teste_python_com_erro()
    teste_python_timeout()
    teste_python_sintaxe_invalida()
    teste_python_caminho_bloqueado()
    print("TODOS_OS_TESTES_EXECUTOR_OK")
