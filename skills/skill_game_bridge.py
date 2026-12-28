"""Bridge para testar código de jogos Godot/Roblox."""
import subprocess
import json
from pathlib import Path

def validar_gdscript(codigo: str) -> dict:
    """Valida sintaxe de GDScript (Godot)."""
    # GDScript não tem validador standalone, mas podemos checar estrutura básica
    erros = []
    linhas = codigo.split("\n")
    
    for i, linha in enumerate(linhas, 1):
        stripped = linha.strip()
        # Verifica indentação (GDScript usa tabs ou 4 espaços)
        if linha and linha[0] == " " and not linha.startswith("    "):
            erros.append(f"Linha {i}: indentação inconsistente")
        # Verifica keywords básicas
        if stripped.startswith("func ") and not stripped.endswith(":"):
            erros.append(f"Linha {i}: 'func' deve terminar com ':'")
        if stripped.startswith("if ") and not stripped.endswith(":"):
            erros.append(f"Linha {i}: 'if' deve terminar com ':'")
        if stripped.startswith("for ") and not stripped.endswith(":"):
            erros.append(f"Linha {i}: 'for' deve terminar com ':'")
    
    return {
        "valido": len(erros) == 0,
        "erros": erros,
        "linhas": len(linhas)
    }

def validar_lua(codigo: str) -> dict:
    """Valida sintaxe Lua (Roblox)."""
    try:
        # Usa luac se disponível
        r = subprocess.run(
            ["luac", "-p", "-"],
            input=codigo, capture_output=True, text=True, timeout=5
        )
        if r.returncode == 0:
            return {"valido": True, "erros": []}
        return {"valido": False, "erros": [r.stderr.strip()]}
    except FileNotFoundError:
        # Fallback: validação básica
        erros = []
        if "end" not in codigo and ("function" in codigo or "if" in codigo or "for" in codigo):
            erros.append("Possível 'end' faltando")
        return {
            "valido": len(erros) == 0,
            "erros": erros,
            "nota": "Validação básica (luac não disponível)"
        }

def criar_template_godot(tipo: str) -> str:
    """Cria template GDScript para Godot."""
    templates = {
        "node2d": """extends Node2D

func _ready():
    print("Node2D pronto")

func _process(delta):
    pass
""",
        "character": """extends CharacterBody2D

const SPEED = 300.0
const JUMP_VELOCITY = -400.0

func _physics_process(delta):
    if not is_on_floor():
        velocity += get_gravity() * delta
    
    if Input.is_action_just_pressed("ui_accept") and is_on_floor():
        velocity.y = JUMP_VELOCITY
    
    var direction = Input.get_axis("ui_left", "ui_right")
    if direction:
        velocity.x = direction * SPEED
    else:
        velocity.x = move_toward(velocity.x, 0, SPEED)
    
    move_and_slide()
""",
        "ui": """extends Control

func _ready():
    var button = $Button
    button.pressed.connect(_on_button_pressed)

func _on_button_pressed():
    print("Botão pressionado!")
"""
    }
    return templates.get(tipo, templates["node2d"])


def criar_template_roblox(tipo: str) -> str:
    """Cria template Lua para Roblox."""
    templates = {
        "player_script": '''-- Script do jogador (ServerScriptService)
local Players = game:GetService("Players")

Players.PlayerAdded:Connect(function(player)
    print(player.Name .. " entrou no jogo!")
    
    player.CharacterAdded:Connect(function(character)
        local humanoid = character:WaitForChild("Humanoid")
        humanoid.WalkSpeed = 20
        humanoid.JumpPower = 60
    end)
end)
''',
        "gui_button": '''-- Script de botão (StarterGui)
local button = script.Parent

button.MouseButton1Click:Connect(function()
    print("Botão clicado!")
    -- Exemplo: dar item ao jogador
    local player = game.Players.LocalPlayer
    player.leaderstats.Coins.Value = player.leaderstats.Coins.Value + 10
end)
''',
        "leaderstats": '''-- Leaderstats (ServerScriptService)
local Players = game:GetService("Players")

Players.PlayerAdded:Connect(function(player)
    local leaderstats = Instance.new("Folder")
    leaderstats.Name = "leaderstats"
    leaderstats.Parent = player
    
    local coins = Instance.new("IntValue")
    coins.Name = "Coins"
    coins.Value = 0
    coins.Parent = leaderstats
    
    local level = Instance.new("IntValue")
    level.Name = "Level"
    level.Value = 1
    level.Parent = leaderstats
end)
''',
        "remote_event": '''-- RemoteEvent (ServerScriptService)
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local evento = Instance.new("RemoteEvent")
evento.Name = "MeuEvento"
evento.Parent = ReplicatedStorage

evento.OnServerEvent:Connect(function(player, dados)
    print(player.Name .. " enviou: " .. tostring(dados))
end)
'''
    }
    return templates.get(tipo, templates["player_script"])

if __name__ == "__main__":
    # Teste
    gdscript = "func _ready():\n    print('ola')"
    print("GDScript:", json.dumps(validar_gdscript(gdscript), indent=2))
    
    lua = "function teste() print('ola') end"
    print("Lua:", json.dumps(validar_lua(lua), indent=2))
    
    print("\nTemplate Character2D:")
    print(criar_template_godot("character"))
