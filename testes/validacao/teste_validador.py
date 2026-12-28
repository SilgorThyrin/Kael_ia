"""Testes do validador de codigo."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from core.validador_codigo import validar

def teste_python_valido():
    assert validar("def soma(a, b):\n    return a + b\n", "python")["sucesso"]
    print("ok python valido")

def teste_python_invalido():
    assert not validar("def soma(a, b)\n    return a + b\n", "python")["sucesso"]
    print("ok python invalido detectado")

def teste_gdscript_valido():
    c = "extends CharacterBody2D\nvar gravity = 980.0\nfunc _physics_process(delta):\n    velocity.y += gravity * delta\n    move_and_slide()\n"
    assert validar(c, "gdscript")["sucesso"]
    print("ok gdscript valido")

def teste_gdscript_sem_move():
    c = "extends CharacterBody2D\nfunc _physics_process(delta):\n    velocity.y += 980 * delta\n"
    assert not validar(c, "gdscript")["sucesso"]
    print("ok gdscript sem move_and_slide detectado")

def teste_lua_valido():
    c = 'local part = Instance.new("Part")\npart.Parent = workspace\npart.Touched:Connect(function(hit)\n    print(hit)\nend)\n'
    assert validar(c, "lua")["sucesso"]
    print("ok lua valido")

def teste_lua_desbalanceado():
    c = "local function foo()\n    print(1)\n"
    assert not validar(c, "lua")["sucesso"]
    print("ok lua desbalanceado detectado")

if __name__ == "__main__":
    teste_python_valido()
    teste_python_invalido()
    teste_gdscript_valido()
    teste_gdscript_sem_move()
    teste_lua_valido()
    teste_lua_desbalanceado()
    print("TODOS_OS_TESTES_OK")
