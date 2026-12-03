import json
import os
import shutil
import subprocess
import time
from datetime import datetime

CONTEXTO_PATH = os.path.expanduser("~/Kael_ia/data/contexto_curto.json")
TTL_CONTEXTO = 600
CONFIRMACOES = {
    "sim", "s", "pode", "pode fazer", "faz isso", "faca isso", "faça isso",
    "executa", "executar", "manda ver", "bora", "ok", "confirmo", "prossegue",
    "continua", "aceito", "beleza", "vai"
}
CANCELAMENTOS = {
    "nao", "não", "cancela", "cancelar", "deixa pra la", "deixa pra lá",
    "agora nao", "agora não", "parar", "negativo"
}


def ler_contexto() -> dict:
    if not os.path.exists(CONTEXTO_PATH):
        return {}
    try:
        with open(CONTEXTO_PATH, "r", encoding="utf-8") as fp:
            dados = json.load(fp)
        ts = float(dados.get("_ts", 0))
        if ts and (time.time() - ts) > TTL_CONTEXTO:
            return {}
        return dados if isinstance(dados, dict) else {}
    except Exception:
        return {}


def salvar_contexto(dados: dict) -> None:
    os.makedirs(os.path.dirname(CONTEXTO_PATH), exist_ok=True)
    dados["_ts"] = time.time()
    tmp = CONTEXTO_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fp:
        json.dump(dados, fp, ensure_ascii=False, indent=2)
    os.replace(tmp, CONTEXTO_PATH)


def definir_acao_pendente(tipo: str, alvo: str, descricao: str, projeto: str = "") -> dict:
    ctx = ler_contexto()
    if projeto:
        ctx["ultimo_projeto"] = projeto
    acao = {
        "tipo": tipo,
        "alvo": alvo,
        "descricao": descricao,
        "projeto": projeto or ctx.get("ultimo_projeto", ""),
        "criada_em": time.time(),
    }
    ctx["acao_pendente"] = acao
    salvar_contexto(ctx)
    return acao


def limpar_acao_pendente() -> None:
    ctx = ler_contexto()
    if "acao_pendente" in ctx:
        del ctx["acao_pendente"]
        salvar_contexto(ctx)


def _metricas_aparelho() -> dict:
    mem_disp_mb = None
    try:
        with open("/proc/meminfo", "r", encoding="utf-8") as fp:
            for linha in fp:
                if linha.startswith("MemAvailable:"):
                    kb = int(linha.split()[1])
                    mem_disp_mb = round(kb / 1024)
                    break
    except Exception:
        pass

    motor_8080_ativo = False
    motor_8080_mb = 0
    try:
        pg = subprocess.run(["pgrep", "-f", "llama-server"], capture_output=True, text=True, timeout=3, check=False)
        pids = [p.strip() for p in (pg.stdout or "").splitlines() if p.strip().isdigit()]
        if pids:
            motor_8080_ativo = True
            for pid in pids:
                statm = f"/proc/{pid}/status"
                if os.path.exists(statm):
                    with open(statm, "r", encoding="utf-8") as fp:
                        for ln in fp:
                            if ln.startswith("VmRSS:"):
                                motor_8080_mb += round(int(ln.split()[1]) / 1024)
                                break
    except Exception:
        pass

    bateria_pct = None
    carregando = None
    if shutil.which("termux-battery-status"):
        try:
            bat = subprocess.run(["termux-battery-status"], capture_output=True, text=True, timeout=3, check=False)
            if bat.returncode == 0 and bat.stdout.strip():
                bdata = json.loads(bat.stdout)
                bateria_pct = bdata.get("percentage")
                carregando = bdata.get("status") == "CHARGING"
        except Exception:
            pass

    return {
        "mem_disponivel_mb": mem_disp_mb,
        "motor_8080_ativo": motor_8080_ativo,
        "motor_8080_mb": motor_8080_mb,
        "bateria_pct": bateria_pct,
        "carregando": carregando,
    }


def gerar_pulso_proativo() -> dict:
    from scripts.inspecao_validador import inspecionar_projeto
    from scripts import controle_apps as ca
    from scripts.memoria_feedback import _carregar as carregar_fb

    hw = _metricas_aparelho()
    proj_info = inspecionar_projeto()
    fila_pc = ca.listar_fila_pc(apenas_pendentes=True)
    fb_dados = carregar_fb().get("feedback_rotas", {})
    ctx = ler_contexto()

    rotas_instaveis = []
    for chave, st in fb_dados.items():
        if st.get("falhas", 0) > st.get("sucessos", 0):
            rotas_instaveis.append(f"{chave} ({st['falhas']} falha(s))")

    recomendacao = ""
    acao_auto = None

    try:
        from scripts.otimizador_hardware import diagnosticar_hardware_aparelho, calcular_perfil_ideal
        _hw_m = diagnosticar_hardware_aparelho()
        _perf_m = calcular_perfil_ideal(_hw_m)
        _ideal_m = _perf_m.get("modelo_ideal")
        if _ideal_m and _hw_m.get("modelo_atual") != _ideal_m["nome"]:
            recomendacao = (
                f"Seu aparelho aguenta o modelo **`{_ideal_m['nome']}`** ({_ideal_m['tamanho_mb']} MB), "
                f"superior ao atual (`{_hw_m['modelo_atual']}`). Quer que eu adapte o Kael para ele agora?"
            )
            acao_auto = definir_acao_pendente("otimizar_hardware", _ideal_m["nome"], "Adaptar modelo local ao hardware")
    except Exception:
        pass

    if not recomendacao and hw["motor_8080_ativo"] and hw["mem_disponivel_mb"] is not None and hw["mem_disponivel_mb"] < 900:
        recomendacao = (
            f"O motor local 8080 está consumindo ~{hw['motor_8080_mb']} MB com apenas "
            f"{hw['mem_disponivel_mb']} MB de RAM livre. Quer que eu coloque o motor 8080 para dormir agora?"
        )
        acao_auto = definir_acao_pendente("dormir_motor", "8080", "Colocar motor 8080 em repouso")
    elif rotas_instaveis:
        recomendacao = (
            f"Detectei instabilidade em {len(rotas_instaveis)} rota(s) ({rotas_instaveis[0]}). "
            "Quer que eu rode o diagnóstico completo de logs e auditoria?"
        )
        acao_auto = definir_acao_pendente("diagnosticar_log", "kael_server.log", "Diagnosticar logs e rotas")
    elif proj_info.get("total_arquivos", 0) > 0:
        ativo = ctx.get("ultimo_projeto") or "Ecos_de_Aethelgard"
        recomendacao = (
            f"Há {proj_info['total_arquivos']} arquivo(s) mapeados em `~/Projetos/` (ativo: `{ativo}`). "
            "Quer que eu rode a validação sintática completa e prepare a sincronização para o PC?"
        )
        acao_auto = definir_acao_pendente("pipeline_preparo", ativo, f"Validar e preparar {ativo}", projeto=ativo)

    linhas = [f"**Pulso Operacional do Kael ({datetime.now().strftime('%H:%M')}):**"]
    if hw["mem_disponivel_mb"] is not None:
        estado_8080 = f"ATIVO (~{hw['motor_8080_mb']} MB)" if hw["motor_8080_ativo"] else "DORMINDO (0 RAM)"
        linhas.append(f"- **Memória / Motor 8080:** {hw['mem_disponivel_mb']} MB livres | Motor 8080: **{estado_8080}**")
    if hw["bateria_pct"] is not None:
        carga_txt = " (carregando)" if hw["carregando"] else ""
        linhas.append(f"- **Bateria:** {hw['bateria_pct']}%{carga_txt}")
    linhas.append(f"- **Workspace `~/Projetos/`:** {proj_info.get('total_arquivos', 0)} arquivo(s) | Fila PC pendente: {len(fila_pc)}")
    if rotas_instaveis:
        linhas.append("- **Alertas de rotas Android:** " + ", ".join(rotas_instaveis[:4]))
    if recomendacao:
        linhas.append(f"\n**Próximo passo sugerido:** {recomendacao} *(responda **sim** para executar)*")

    return {
        "ok": True,
        "hardware": hw,
        "projetos_total": proj_info.get("total_arquivos", 0),
        "fila_pc_pendentes": len(fila_pc),
        "rotas_instaveis": rotas_instaveis,
        "acao_pendente": acao_auto,
        "relatorio": "\n".join(linhas),
    }


def executar_pipeline_preparo(nome_projeto: str = None) -> str:
    from scripts.inspecao_validador import inspecionar_projeto, validar_projeto
    from scripts.memoria_feedback import registrar_execucao

    info = inspecionar_projeto(nome_projeto=nome_projeto)
    if not info.get("ok"):
        return info.get("erro", "Projeto não encontrado.")

    val = validar_projeto(nome_projeto=nome_projeto)
    if not val.get("ok"):
        registrar_execucao("pipeline_autonomo", "preparo_projeto", False, detalhe=str(val.get("com_erro", [])[:1]))
        erros = [f"- `{e['arquivo']}`: {'; '.join(e['erros'])}" for e in val.get("com_erro", [])[:6]]
        return "**Pipeline interrompido na validação sintática:**\n" + "\n".join(erros)

    # Espelha arquivos validados para ~/storage/shared/GodotProjetos/
    src_base = info["alvo"]
    shared_root = os.path.expanduser("~/storage/shared/GodotProjetos")
    copiados = 0
    if os.path.exists(os.path.expanduser("~/storage/shared")):
        os.makedirs(shared_root, exist_ok=True)
        for item in info.get("arquivos", []):
            orig = os.path.join(os.path.expanduser("~/Projetos"), item["relativo"])
            dest = os.path.join(shared_root, item["relativo"])
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copy2(orig, dest)
            copiados += 1

    registrar_execucao("pipeline_autonomo", "preparo_projeto", True, detalhe=f"{copiados} espelhados")
    alvo_label = nome_projeto or "todos os projetos"
    definir_acao_pendente(
        "enfileirar_pc",
        "sincronizar_aethelgard",
        "Enfileirar sincronização do projeto para o PC Windows",
        projeto=nome_projeto or "Ecos_de_Aethelgard",
    )
    return (
        f"**Pipeline concluído com sucesso ({alvo_label}):**\n"
        f"- **Validação:** {val.get('scripts_verificados', 0)} script(s) sem erros sintáticos.\n"
        f"- **Espelhamento:** {copiados} arquivo(s) sincronizados em `~/storage/shared/GodotProjetos/`.\n\n"
        "Quer que eu já deixe a tarefa **sincronizar_aethelgard** enfileirada para o PC Windows? *(responda **sim** para confirmar)*"
    )


def resumo_situacional_compacto(max_chars: int = 340) -> str:
    try:
        from scripts.inspecao_validador import inspecionar_projeto
        from scripts import controle_apps as ca
        ctx = ler_contexto()
        ativo = ctx.get("ultimo_projeto") or "Ecos_de_Aethelgard"
        proj = inspecionar_projeto()
        pend_pc = len(ca.listar_fila_pc(apenas_pendentes=True))
        hw = _metricas_aparelho()
        motor = "8080-ATIVO" if hw.get("motor_8080_ativo") else "8080-DORMINDO"
        txt = (
            f"[Estado real: projeto_ativo={ativo}; "
            f"arquivos_projetos={proj.get('total_arquivos', 0)}; "
            f"fila_pc_pendente={pend_pc}; motor={motor}]"
        )
        return txt[:max_chars]
    except Exception:
        return ""


def gerar_servico_luau_knit(nome_servico: str = "MountService") -> str:
    import re as _re
    from scripts.inspecao_validador import validar_projeto
    from scripts.consciencia_kael import atualizar_mapa_semantico, registrar_evento_consciencia

    limpo = _re.sub(r"[^a-zA-Z0-9_]", "", (nome_servico or "MountService").strip()) or "MountService"
    if not limpo.endswith("Service"):
        limpo += "Service"

    base_dir = os.path.expanduser("~/Projetos/Ecos_de_Aethelgard/src/ServerScriptService/Services")
    os.makedirs(base_dir, exist_ok=True)
    destino = os.path.join(base_dir, f"{limpo}.lua")

    if limpo == "MountService":
        codigo = """--!strict
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Knit = require(ReplicatedStorage.Packages.Knit)

export type MountConfig = {
	Id: string,
	Nome: string,
	VelocidadeBase: number,
	MultiplicadorSprint: number,
	DesbloqueadoPadrao: boolean,
}

export type PlayerMountState = {
	Ativa: boolean,
	MontariaAtual: string?,
	SprintAtivo: boolean,
	Desbloqueadas: { [string]: boolean },
}

local CATALOGO_MONTARIAS: { [string]: MountConfig } = {
	CAVALO_CAMPONES = {
		Id = "CAVALO_CAMPONES",
		Nome = "Cavalo Campones",
		VelocidadeBase = 28,
		MultiplicadorSprint = 1.35,
		DesbloqueadoPadrao = true,
	},
	LOBO_SOMBRIO = {
		Id = "LOBO_SOMBRIO",
		Nome = "Lobo Sombrio",
		VelocidadeBase = 34,
		MultiplicadorSprint = 1.45,
		DesbloqueadoPadrao = false,
	},
	GRIFO_REAL = {
		Id = "GRIFO_REAL",
		Nome = "Grifo Real",
		VelocidadeBase = 42,
		MultiplicadorSprint = 1.55,
		DesbloqueadoPadrao = false,
	},
}

local VELOCIDADE_PADRAO_HUMANOID = 16

local MountService = Knit.CreateService({
	Name = "MountService",
	Client = {
		MountStateChanged = Knit.CreateSignal(),
	},
})

local _playerStates: { [Player]: PlayerMountState } = {}

local function getDefaultState(): PlayerMountState
	local desbloqueadas: { [string]: boolean } = {}
	for id, cfg in pairs(CATALOGO_MONTARIAS) do
		if cfg.DesbloqueadoPadrao then
			desbloqueadas[id] = true
		end
	end
	return {
		Ativa = false,
		MontariaAtual = nil,
		SprintAtivo = false,
		Desbloqueadas = desbloqueadas,
	}
end

function MountService.Client:Montar(player: Player, mountId: string?): (boolean, string)
	return self.Server:Montar(player, mountId)
end

function MountService.Client:Desmontar(player: Player): boolean
	return self.Server:Desmontar(player)
end

function MountService.Client:AlternarSprint(player: Player, ativo: boolean): boolean
	return self.Server:AlternarSprint(player, ativo)
end

function MountService.Client:ObterEstado(player: Player): PlayerMountState?
	return self.Server:ObterEstado(player)
end

function MountService:ObterEstado(player: Player): PlayerMountState?
	return _playerStates[player]
end

function MountService:RegistrarMontaria(player: Player, mountId: string): boolean
	local config = CATALOGO_MONTARIAS[mountId]
	if not config then
		return false
	end
	local state = _playerStates[player]
	if not state then
		return false
	end
	state.Desbloqueadas[mountId] = true
	self.Client.MountStateChanged:Fire(player, state)
	return true
end

function MountService:Montar(player: Player, mountId: string?): (boolean, string)
	local state = _playerStates[player]
	if not state then
		return false, "Estado do jogador indisponivel"
	end

	local alvoId = mountId or "CAVALO_CAMPONES"
	local config = CATALOGO_MONTARIAS[alvoId]
	if not config then
		return false, "Montaria inexistente"
	end

	if not state.Desbloqueadas[alvoId] then
		return false, "Montaria bloqueada"
	end

	local character = player.Character
	if not character then
		return false, "Personagem nao encontrado"
	end

	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if not humanoid or humanoid.Health <= 0 then
		return false, "Humanoid invalido"
	end

	state.Ativa = true
	state.MontariaAtual = alvoId
	state.SprintAtivo = false
	humanoid.WalkSpeed = config.VelocidadeBase
	self.Client.MountStateChanged:Fire(player, state)
	return true, config.Nome
end

function MountService:Desmontar(player: Player): boolean
	local state = _playerStates[player]
	if not state or not state.Ativa then
		return false
	end

	state.Ativa = false
	state.MontariaAtual = nil
	state.SprintAtivo = false

	local character = player.Character
	if character then
		local humanoid = character:FindFirstChildOfClass("Humanoid")
		if humanoid then
			humanoid.WalkSpeed = VELOCIDADE_PADRAO_HUMANOID
		end
	end

	self.Client.MountStateChanged:Fire(player, state)
	return true
end

function MountService:AlternarSprint(player: Player, ativo: boolean): boolean
	local state = _playerStates[player]
	if not state or not state.Ativa or not state.MontariaAtual then
		return false
	end

	local config = CATALOGO_MONTARIAS[state.MontariaAtual]
	if not config then
		return false
	end

	state.SprintAtivo = ativo
	local character = player.Character
	if character then
		local humanoid = character:FindFirstChildOfClass("Humanoid")
		if humanoid then
			local mult = if ativo then config.MultiplicadorSprint else 1
			humanoid.WalkSpeed = config.VelocidadeBase * mult
		end
	end

	self.Client.MountStateChanged:Fire(player, state)
	return true
end

function MountService:KnitInit()
	Players.PlayerAdded:Connect(function(player: Player)
		_playerStates[player] = getDefaultState()
	end)

	Players.PlayerRemoving:Connect(function(player: Player)
		_playerStates[player] = nil
	end)

	for _, player in ipairs(Players:GetPlayers()) do
		if not _playerStates[player] then
			_playerStates[player] = getDefaultState()
		end
	end
end

function MountService:KnitStart()
end

return MountService
"""
    else:
        codigo = f"""--!strict
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Knit = require(ReplicatedStorage.Packages.Knit)

export type ServiceState = {{
	Ativo: boolean,
}}

local {limpo} = Knit.CreateService({{
	Name = "{limpo}",
	Client = {{
		StateUpdated = Knit.CreateSignal(),
	}},
}})

local _states: {{ [Player]: ServiceState }} = {{}}

function {limpo}.Client:ObterEstado(player: Player): ServiceState?
	return self.Server:ObterEstado(player)
end

function {limpo}:ObterEstado(player: Player): ServiceState?
	return _states[player]
end

function {limpo}:KnitInit()
	Players.PlayerAdded:Connect(function(player: Player)
		_states[player] = {{ Ativo = true }}
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		_states[player] = nil
	end)
end

function {limpo}:KnitStart()
end

return {limpo}
"""

    with open(destino, "w", encoding="utf-8") as fp:
        fp.write(codigo)

    atualizar_mapa_semantico()
    val = validar_projeto("Ecos_de_Aethelgard")
    registrar_evento_consciencia("codigo_luau", f"{limpo}.lua gerado e validado (ok={val.get('ok')})")

    if not val.get("ok"):
        erros = [f"- `{e['arquivo']}`: {'; '.join(e['erros'])}" for e in val.get("com_erro", [])[:4]]
        return f"**`{limpo}.lua` criado, mas falhou na validação:**\n" + "\n".join(erros)

    definir_acao_pendente(
        "enfileirar_pc",
        "sincronizar_aethelgard",
        f"Enfileirar sincronização de {limpo}.lua para o PC Windows",
        projeto="Ecos_de_Aethelgard",
    )
    return (
        f"**`{limpo}.lua` criado e validado com sucesso (`--!strict` + Knit):**\n"
        f"- **Caminho:** `~/Projetos/Ecos_de_Aethelgard/src/ServerScriptService/Services/{limpo}.lua`\n"
        f"- **Validação sintática:** APROVADA ({val.get('scripts_verificados', 0)} script(s) verificados).\n\n"
        f"Quer que eu já deixe **sincronizar_aethelgard** enfileirado para o PC Windows? *(responda **sim** para confirmar)*"
    )


def tentar_executar_confirmacao(texto_usuario: str) -> str:
    norm = (texto_usuario or "").strip().lower().rstrip(".!?")
    if norm in CANCELAMENTOS:
        ctx = ler_contexto()
        if isinstance(ctx.get("acao_pendente"), dict):
            limpar_acao_pendente()
            return "Ação pendente cancelada."
        return ""
    if norm not in CONFIRMACOES:
        return ""

    ctx = ler_contexto()
    acao = ctx.get("acao_pendente")
    if not isinstance(acao, dict):
        return "Nenhuma ação pendente no momento. Peça **pulso** ou envie o comando desejado."

    if (time.time() - float(acao.get("criada_em", 0))) > 300:
        limpar_acao_pendente()
        return "A ação anterior expirou. Peça **pulso** para atualizar o próximo passo."

    limpar_acao_pendente()
    tipo = acao.get("tipo", "")
    alvo = acao.get("alvo", "")

    if tipo == "otimizar_hardware":
        from scripts.otimizador_hardware import otimizar_e_adaptar_aparelho
        return otimizar_e_adaptar_aparelho(aplicar=True).get("relatorio", "")

    if tipo == "dormir_motor":
        try:
            subprocess.run(["pkill", "-f", "llama-server"], capture_output=True, timeout=5, check=False)
            return "Motor local **8080** encerrado com sucesso — RAM liberada mantendo a API **8000** ativa."
        except Exception as exc:
            return f"Não consegui encerrar o motor 8080: {exc}"

    if tipo == "pipeline_preparo":
        return executar_pipeline_preparo(nome_projeto=alvo if alvo != "Ecos_de_Aethelgard" else None)

    if tipo == "gerar_servico_luau":
        return gerar_servico_luau_knit(alvo or "MountService")

    if tipo == "diagnosticar_log":
        from scripts.consciencia_kael import verificar_ultimos_erros_log
        from scripts.auditor_kael import formatar_relatorio_auditoria
        erros = verificar_ultimos_erros_log()
        cab = "**Alertas nos logs:**\n" + "\n".join(f"- {e}" for e in erros) if erros else "**Logs:** nenhum traceback recente encontrado."
        return cab + "\n\n" + formatar_relatorio_auditoria()

    if tipo == "enfileirar_pc":
        from scripts import controle_apps as ca
        res = ca.enfileirar_comando_pc(alvo or "sincronizar_aethelgard", {"origem": "confirmacao_encadeada"})
        if res.get("ok"):
            item = res.get("item", {})
            return f"Tarefa **{item.get('chave')}** (`{item.get('id')}`) enfileirada para o PC Windows com sucesso."
        return f"Falha ao enfileirar tarefa para o PC: {res.get('erro')}"

    return ""
