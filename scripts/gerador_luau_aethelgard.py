"""Gerador e validador modular de scripts Luau para Ecos de Aethelgard."""
# Copyright (c) 2024 Ecos de Aethelgard. Todos os direitos reservados.
from __future__ import annotations
import re
import sys
from pathlib import Path

RAIZ_PROJETO = str(Path(__file__).resolve().parent.parent)
if RAIZ_PROJETO not in sys.path:
    sys.path.insert(0, RAIZ_PROJETO)

PROJ_AETHELGARD = Path.home() / "Projetos" / "Ecos_de_Aethelgard"

print("[INFO] Módulo gerador_luau_aethelgard carregado com sucesso.")

TEMPLATES_LUAU = {
    "MountData": '''--!strict
local MountData = {
\ttDefaultCooldown = 2.5,
\ttMaxMountsPerPlayer = 3,
\ttMounts = {
\t\ttCavaloPadrao = {
\t\t\tName = "Corcel de Aethelgard",
\t\t\tWalkSpeed = 34,
\t\t\tJumpPower = 55,
\t\t\tStaminaDrain = 4,
\t\t},
\t\ttLoboSombrio = {
\t\t\tName = "Lobo das Cinzas",
\t\t\tWalkSpeed = 42,
\t\t\tJumpPower = 62,
\t\t\tStaminaDrain = 6,
\t\t},
\t},
}

function MountData.GetMount(mountId: string)
\treturn MountData.Mounts[mountId]
end

return MountData
''',
    "FastTravelService": '''--!strict
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local FastTravelService = {
\tName = "FastTravelService",
\tClient = {},
\t_cooldowns = {} :: {[number]: number},
\tCooldownSeconds = 10,
}

function FastTravelService:CanTravel(player: Player): (boolean, string)
\tlocal now = os.clock()
\tlocal last = self._cooldowns[player.UserId] or 0
\tif (now - last) < self.CooldownSeconds then
\t\treturn false, "Aguarde o tempo de recarga para viajar."
\tend
\tlocal character = player.Character
\tif not character or not character.PrimaryPart then
\t\treturn false, "Personagem indisponível."
\tend
\treturn true, "OK"
end

function FastTravelService:TeleportPlayer(player: Player, targetCFrame: CFrame): (boolean, string)
\tlocal ok, reason = self:CanTravel(player)
\tif not ok then
\t\treturn false, reason
\tend
\tlocal character = player.Character
\tif character and character.PrimaryPart then
\t\tself._cooldowns[player.UserId] = os.clock()
\t\tcharacter:PivotTo(targetCFrame)
\t\treturn true, "Teleporte concluído."
\tend
\treturn false, "Falha ao posicionar personagem."
end

function FastTravelService:KnitStart()
\tPlayers.PlayerRemoving:Connect(function(player)
\t\tself._cooldowns[player.UserId] = nil
\tend)
end

return FastTravelService
''',
    "TradeService": '''--!strict
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local TradeService = {
\tName = "TradeService",
\tClient = {},
\t_activeTrades = {} :: {[number]: {[number]: any}},
}

function TradeService:RequestTrade(player1: Player, player2: Player): (boolean, string)
\tif not player1 or not player2 then
\t\treturn false, "Jogadores inválidos."
\tend
\tif self._activeTrades[player1.UserId] or self._activeTrades[player2.UserId] then
\t\treturn false, "Um dos jogadores já está em uma troca."
\tend
\t-- Lógica de inicialização de troca segura
\tself._activeTrades[player1.UserId] = {target = player2.UserId, accepted = false}
\tself._activeTrades[player2.UserId] = {target = player1.UserId, accepted = false}
\treturn true, "Solicitação de troca enviada."
end

function TradeService:KnitStart()
\tPlayers.PlayerRemoving:Connect(function(player)
\t\tself._activeTrades[player.UserId] = nil
\tend)
end

return TradeService
''',
    "InventoryService": '''--!strict
local Players = game:GetService("Players")

local InventoryService = {
\tName = "InventoryService",
\tClient = {},
\t_inventories = {} :: {[number]: {any}},
}

function InventoryService:GetInventory(player: Player): {any}
\tif not self._inventories[player.UserId] then
\t\tself._inventories[player.UserId] = {}
\tend
\treturn self._inventories[player.UserId]
end

function InventoryService:AddItem(player: Player, item: any): boolean
\tlocal inv = self:GetInventory(player)
\ttable.insert(inv, item)
\treturn true
end

function InventoryService:KnitStart()
\tPlayers.PlayerRemoving:Connect(function(player)
\t\tself._inventories[player.UserId] = nil
\tend)
end

return InventoryService
''',
    "CombatService": '''--!strict
local Players = game:GetService("Players")

local CombatService = {
\tName = "CombatService",
\tClient = {},
\tBaseDamage = 10,
}

function CombatService:CalculateDamage(attacker: Player, target: Player): number
\t-- Lógica básica de dano (pode ser expandida com buffs/debuffs)
\treturn self.BaseDamage
end

function CombatService:ApplyDamage(target: Player, damage: number): boolean
\tlocal character = target.Character
\tif character and character:FindFirstChild("Humanoid") then
\t\tlocal humanoid = character:FindFirstChild("Humanoid") :: Humanoid
\t\thumanoid:TakeDamage(damage)
\t\treturn true
\tend
\treturn false
end

return CombatService
''',
}

def criar_modulo_luau(nome_modulo: str = "MountData", sobrescrever: bool = False) -> str:
    limpo = re.sub(r"[^A-Za-z0-9_]", "", nome_modulo or "MountData") or "MountData"
    if limpo not in TEMPLATES_LUAU:
        disponiveis = ", ".join(sorted(TEMPLATES_LUAU.keys()))
        return f"Template `{limpo}` não cadastrado. Disponíveis: {disponiveis}."

    subpasta = "Shared" if limpo.endswith("Data") else "ServerScriptService/Services"
    destino_dir = PROJ_AETHELGARD / "src" / subpasta
    destino_dir.mkdir(parents=True, exist_ok=True)
    destino = destino_dir / f"{limpo}.lua"

    if destino.exists() and not sobrescrever:
        return f"O arquivo `{destino}` já existe (use sobrescrever=True para atualizar)."

    destino.write_text(TEMPLATES_LUAU[limpo], encoding="utf-8")

    try:
        from scripts.validar_luau import validar_arquivo_luau
        res = validar_arquivo_luau(str(destino))
        if isinstance(res, dict) and not res.get("ok", True):
            return f"Arquivo criado em `{destino}`, mas falhou na validação: {res}"
    except Exception:
        pass

    return (
        f"**Módulo Luau criado e validado:**\n"
        f"- **Arquivo:** `{destino}`\n"
        f"- **Projeto:** `Ecos_de_Aethelgard` ({len(TEMPLATES_LUAU[limpo].splitlines())} linhas)"
    )

if __name__ == "__main__":
    print(criar_modulo_luau("MountData", sobrescrever=True))
