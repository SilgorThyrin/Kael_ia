import json
import os
import shutil
import subprocess
from datetime import datetime

MODELOS_DIR = os.path.expanduser("~/modelos")
SYMLINK_MODELO = os.path.join(MODELOS_DIR, "modelo_local.gguf")
START_ZUMBI_SH = os.path.expanduser("~/Kael_ia/start_motor_zumbi.sh")
PERFIL_HW_PATH = os.path.expanduser("~/Kael_ia/data/perfil_hardware.json")


def _getprop(prop: str) -> str:
    if not shutil.which("getprop"):
        return ""
    try:
        r = subprocess.run(["getprop", prop], capture_output=True, text=True, timeout=2, check=False)
        return (r.stdout or "").strip()
    except Exception:
        return ""


def diagnosticar_hardware_aparelho() -> dict:
    fabricante = _getprop("ro.product.manufacturer")
    modelo_hw = _getprop("ro.product.model")
    soc = _getprop("ro.soc.model") or _getprop("ro.board.platform")
    arch = os.uname().machine
    nucleos = os.cpu_count() or 4

    mem_total_mb = 0
    mem_disp_mb = 0
    swap_total_mb = 0
    try:
        with open("/proc/meminfo", "r", encoding="utf-8") as fp:
            for linha in fp:
                partes = linha.split()
                if len(partes) < 2:
                    continue
                val_mb = round(int(partes[1]) / 1024)
                if linha.startswith("MemTotal:"):
                    mem_total_mb = val_mb
                elif linha.startswith("MemAvailable:"):
                    mem_disp_mb = val_mb
                elif linha.startswith("SwapTotal:"):
                    swap_total_mb = val_mb
    except Exception:
        pass

    # Verifica consumo atual do llama-server (8080) para calcular RAM livre real antes da troca
    motor_ativo = False
    motor_rss_mb = 0
    try:
        pg = subprocess.run(["pgrep", "-f", "llama-server"], capture_output=True, text=True, timeout=3, check=False)
        pids = [p.strip() for p in (pg.stdout or "").splitlines() if p.strip().isdigit()]
        if pids:
            motor_ativo = True
            for pid in pids:
                statm = f"/proc/{pid}/status"
                if os.path.exists(statm):
                    with open(statm, "r", encoding="utf-8") as fp:
                        for ln in fp:
                            if ln.startswith("VmRSS:"):
                                motor_rss_mb += round(int(ln.split()[1]) / 1024)
                                break
    except Exception:
        pass

    ram_livre_real_mb = mem_disp_mb + motor_rss_mb

    # Mapeia arquivos .gguf reais em ~/modelos
    modelos_disponiveis = []
    if os.path.isdir(MODELOS_DIR):
        for nome in sorted(os.listdir(MODELOS_DIR)):
            if not nome.endswith(".gguf") or nome == "modelo_local.gguf":
                continue
            caminho = os.path.join(MODELOS_DIR, nome)
            if not os.path.isfile(caminho):
                continue
            tamanho_mb = round(os.path.getsize(caminho) / (1024 * 1024))
            low_n = nome.lower()
            # Estimativa segura de RAM mínima (arquivo + contexto + margem contra LMK Android)
            ram_minima_mb = max(750, round(tamanho_mb * 1.45) + 250)
            score = tamanho_mb
            if "deepseek" in low_n or "r1" in low_n or "coder" in low_n:
                score += 300
            elif "qwen2.5-1.5b" in low_n or "qwen2.5-3b" in low_n or "llama-3" in low_n:
                score += 200
            modelos_disponiveis.append({
                "nome": nome,
                "caminho": caminho,
                "tamanho_mb": tamanho_mb,
                "ram_minima_mb": ram_minima_mb,
                "score": score,
            })

    modelo_atual_path = os.path.realpath(SYMLINK_MODELO) if os.path.exists(SYMLINK_MODELO) else ""
    modelo_atual_nome = os.path.basename(modelo_atual_path) if modelo_atual_path else "nenhum"

    return {
        "dispositivo": f"{fabricante} {modelo_hw}".strip() or "Android Termux",
        "soc": soc or "desconhecido",
        "arch": arch,
        "nucleos": nucleos,
        "mem_total_mb": mem_total_mb,
        "mem_disponivel_mb": mem_disp_mb,
        "ram_livre_real_mb": ram_livre_real_mb,
        "swap_total_mb": swap_total_mb,
        "motor_ativo": motor_ativo,
        "motor_rss_mb": motor_rss_mb,
        "modelo_atual": modelo_atual_nome,
        "modelos_disponiveis": modelos_disponiveis,
    }


def calcular_perfil_ideal(hw: dict) -> dict:
    ram_real = hw.get("ram_livre_real_mb", 0)
    mem_total = hw.get("mem_total_mb", 0)
    nucleos = hw.get("nucleos", 4)
    candidatos = hw.get("modelos_disponiveis", [])

    # Threads ideais para ARM big.LITTLE (usa núcleos de performance sem travar UI Android)
    if nucleos >= 8:
        threads = 4
    elif nucleos >= 6:
        threads = 3
    else:
        threads = 2

    # Contexto seguro conforme RAM total e disponível
    if mem_total >= 6500 and ram_real >= 1750:
        ctx_size = 2048
        tier = "ALTO_DESEMPENHO"
    elif ram_real >= 1100:
        ctx_size = 2048
        tier = "EQUILIBRADO"
    else:
        ctx_size = 1024
        threads = 2
        tier = "ECONOMIA_RAM"

    compativeis = [m for m in candidatos if ram_real >= m["ram_minima_mb"]]
    if compativeis:
        escolhido = max(compativeis, key=lambda x: x["score"])
    elif candidatos:
        escolhido = min(candidatos, key=lambda x: x["tamanho_mb"])
    else:
        escolhido = None

    return {
        "tier": tier,
        "threads": threads,
        "ctx_size": ctx_size,
        "modelo_ideal": escolhido,
    }


def otimizar_e_adaptar_aparelho(aplicar: bool = True) -> dict:
    from scripts.memoria_feedback import registrar_execucao

    hw = diagnosticar_hardware_aparelho()
    perfil = calcular_perfil_ideal(hw)
    escolhido = perfil.get("modelo_ideal")

    if not escolhido:
        return {
            "ok": False,
            "relatorio": "Nenhum arquivo `.gguf` encontrado em `~/modelos/` para configurar o motor local.",
        }

    mudou_modelo = hw["modelo_atual"] != escolhido["nome"]
    zumbi_desatualizado = False
    if os.path.exists(START_ZUMBI_SH):
        with open(START_ZUMBI_SH, "r", encoding="utf-8", errors="ignore") as fp:
            sh_txt = fp.read()
        if f"--threads {perfil['threads']}" not in sh_txt or f"--ctx-size {perfil['ctx_size']}" not in sh_txt or "modelo_local.gguf" not in sh_txt:
            zumbi_desatualizado = True

    acoes_feitas = []
    if aplicar and (mudou_modelo or zumbi_desatualizado or not os.path.exists(PERFIL_HW_PATH)):
        os.makedirs(MODELOS_DIR, exist_ok=True)
        tmp_link = SYMLINK_MODELO + ".tmp"
        if os.path.lexists(tmp_link):
            os.remove(tmp_link)
        os.symlink(escolhido["caminho"], tmp_link)
        os.replace(tmp_link, SYMLINK_MODELO)
        if mudou_modelo:
            acoes_feitas.append(f"Modelo ativo alterado de `{hw['modelo_atual']}` para **`{escolhido['nome']}`**")

        novo_zumbi = (
            "#!/bin/bash\n"
            "termux-wake-lock\n"
            'echo "🛡️ Iniciando protocolo de auto-restart do Motor Kael..."\n'
            "while true; do\n"
            '    echo "🔄 Iniciando llama-server..."\n'
            f"    llama-server --model {SYMLINK_MODELO} --port 8080 --host 127.0.0.1 "
            f"--ctx-size {perfil['ctx_size']} --threads {perfil['threads']}\n"
            '    echo "⚠️ O servidor caiu. Reiniciando em 1 segundo..."\n'
            "    sleep 1\n"
            "done\n"
        )
        with open(START_ZUMBI_SH, "w", encoding="utf-8") as fp:
            fp.write(novo_zumbi)
        os.chmod(START_ZUMBI_SH, 0o755)
        if zumbi_desatualizado:
            acoes_feitas.append(f"Parâmetros ajustados para `--ctx-size {perfil['ctx_size']}` e `--threads {perfil['threads']}`")

        os.makedirs(os.path.dirname(PERFIL_HW_PATH), exist_ok=True)
        dados_salvos = {
            "dispositivo": hw["dispositivo"],
            "soc": hw["soc"],
            "nucleos": hw["nucleos"],
            "mem_total_mb": hw["mem_total_mb"],
            "ram_livre_real_mb": hw["ram_livre_real_mb"],
            "tier": perfil["tier"],
            "modelo_escolhido": escolhido["nome"],
            "caminho_modelo": escolhido["caminho"],
            "ctx_size": perfil["ctx_size"],
            "threads": perfil["threads"],
            "atualizado_em": datetime.now().isoformat(timespec="seconds"),
        }
        with open(PERFIL_HW_PATH, "w", encoding="utf-8") as fp:
            json.dump(dados_salvos, fp, ensure_ascii=False, indent=2)

        # Se o motor 8080 estava acordado, reinicia para carregar o novo modelo na RAM
        if hw["motor_ativo"] and (mudou_modelo or zumbi_desatualizado):
            subprocess.run(["pkill", "-f", "llama-server"], capture_output=True, timeout=5, check=False)
            acoes_feitas.append("Motor 8080 reiniciado para aplicar o novo perfil no próximo turno")

        registrar_execucao("hardware_adaptativo", escolhido["nome"], True, detalhe=f"ctx={perfil['ctx_size']},th={perfil['threads']}")

    linhas = [
        f"**Varredura de Hardware e Auto-Adaptação (`{hw['dispositivo']}`):**",
        f"- **CPU / Arquitetura:** `{hw['soc']}` (`{hw['arch']}`, {hw['nucleos']} núcleos)",
        f"- **Memória:** {hw['mem_total_mb']} MB total | **{hw['ram_livre_real_mb']} MB livres reais** (Swap: {hw['swap_total_mb']} MB)",
        f"- **Modelos `.gguf` encontrados ({len(hw['modelos_disponiveis'])}):** "
        + ", ".join(f"`{m['nome']}` ({m['tamanho_mb']} MB, mín. {m['ram_minima_mb']} MB)" for m in hw["modelos_disponiveis"]),
        f"- **Perfil escolhido ({perfil['tier']}):** **`{escolhido['nome']}`** | `--ctx-size {perfil['ctx_size']}` | `--threads {perfil['threads']}`",
    ]
    if acoes_feitas:
        linhas.append("- **Ajustes aplicados automaticamente:** " + "; ".join(acoes_feitas) + ".")
    else:
        linhas.append("- **Status:** O aparelho já está operando com o melhor modelo e parâmetros compatíveis.")

    return {
        "ok": True,
        "hardware": hw,
        "perfil": perfil,
        "alterado": bool(acoes_feitas),
        "relatorio": "\n".join(linhas),
    }
