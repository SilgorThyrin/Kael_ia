"""Pipeline Roblox: gerar código Luau."""

class RobloxPipeline:
    def __init__(self):
        self.templates = {
            "script_jogador": """-- Script de controle do jogador
local player = game.Players.LocalPlayer
local character = player.Character or player.CharacterAdded:Wait()
local humanoid = character:WaitForChild("Humanoid")

-- Configurações
local VELOCIDADE = 16
local FORCA_PULO = 50

-- Conectar eventos
humanoid.Jumping:Connect(function(isJumping)
    if isJumping then
        print("Jogador pulou!")
    end
end)

-- Loop principal
while true do
    task.wait(1)
    -- Lógica do jogo
end
""",
            "script_servidor": """-- Script do servidor
local Players = game:GetService("Players")

Players.PlayerAdded:Connect(function(player)
    print(player.Name .. " entrou no jogo!")
    
    player.CharacterAdded:Connect(function(character)
        local humanoid = character:WaitForChild("Humanoid")
        
        humanoid.Died:Connect(function()
            print(player.Name .. " morreu!")
            task.wait(3)
            player:LoadCharacter()
        end)
    end)
end)

Players.PlayerRemoving:Connect(function(player)
    print(player.Name .. " saiu do jogo!")
end)
""",
            "script_gui": """-- Script de interface
local player = game.Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")

-- Criar ScreenGui
local screenGui = Instance.new("ScreenGui")
screenGui.Name = "MeuGUI"
screenGui.Parent = playerGui

-- Criar Frame
local frame = Instance.new("Frame")
frame.Size = UDim2.new(0, 200, 0, 100)
frame.Position = UDim2.new(0.5, -100, 0.5, -50)
frame.BackgroundColor3 = Color3.fromRGB(50, 50, 50)
frame.Parent = screenGui

-- Criar TextLabel
local label = Instance.new("TextLabel")
label.Size = UDim2.new(1, 0, 1, 0)
label.Text = "Olá, " .. player.Name .. "!"
label.TextColor3 = Color3.fromRGB(255, 255, 255)
label.BackgroundTransparency = 1
label.Parent = frame
"""
        }
    
    def gerar_codigo(self, tipo: str, customizacoes: dict = None) -> dict:
        """Gera código Luau baseado em template."""
        if tipo not in self.templates:
            return {"sucesso": False, "erro": f"Template '{tipo}' não encontrado"}
        
        codigo = self.templates[tipo]
        
        # Aplicar customizações
        if customizacoes:
            for chave, valor in customizacoes.items():
                codigo = codigo.replace(f"local {chave} = ", f"local {chave} = {valor}")
        
        return {
            "sucesso": True,
            "tipo": tipo,
            "codigo": codigo,
            "tamanho": len(codigo)
        }
    
    def validar_sintaxe(self, codigo: str) -> dict:
        """Valida sintaxe Luau (verificação básica)."""
        erros = []
        
        # Verifica balanceamento de blocos
        blocos_abertos = codigo.count('function') + codigo.count('if ') + codigo.count('for ') + codigo.count('while ')
        blocos_fechados = codigo.count('end')
        
        if blocos_abertos != blocos_fechados:
            erros.append(f"Blocos desbalanceados: {blocos_abertos} abertos, {blocos_fechados} fechados (end)")
        
        # Verifica uso de 'then' após 'if'
        import re
        ifs_sem_then = len(re.findall(r'if\s+.*?(?<!then)\s*$', codigo, re.MULTILINE))
        if ifs_sem_then > 0:
            erros.append(f"{ifs_sem_then} comando(s) 'if' sem 'then'")
        
        return {
            "valido": len(erros) == 0,
            "erros": erros,
            "linhas": len(codigo.split('\n'))
        }

roblox = RobloxPipeline()
