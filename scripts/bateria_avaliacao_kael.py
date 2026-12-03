import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import json
import os
import subprocess
import time
import urllib.request

BASE_URL = "http://127.0.0.1:8000"


def _post_chat(msg: str, motor: str = None, timeout: int = 15) -> tuple[float, dict]:
    payload = {"message": msg}
    if motor:
        payload["motor"] = motor
    t0 = time.time()
    req = urllib.request.Request(
        f"{BASE_URL}/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return round(time.time() - t0, 2), data


def _get_json(path: str, timeout: int = 10) -> dict:
    with urllib.request.urlopen(f"{BASE_URL}{path}", timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _ram_livre_mb() -> int:
    try:
        with open("/proc/meminfo", "r", encoding="utf-8") as fp:
            for ln in fp:
                if ln.startswith("MemAvailable:"):
                    return round(int(ln.split()[1]) / 1024)
    except Exception:
        pass
    return 0


def rodar_bateria():
    from core.llama_lifecycle import status_llama
    from scripts.consciencia_kael import montar_bloco_consciencia_prompt
    from scripts.planejador_autonomo import ler_contexto, limpar_acao_pendente

    limpar_acao_pendente()
    resultados = []
    ram_inicial = _ram_livre_mb()
    print(f"=== BATERIA DE AVALIAÇÃO DO KAEL (RAM livre inicial: {ram_inicial} MB) ===\n")

    # PILAR 1: Hardware Adaptativo
    dt, r1 = _post_chat("varrer aparelho")
    rep1 = r1.get("reply", "")
    ok1 = ("deepseek-r1-1.5b.gguf" in rep1) and ("2048" in rep1) and dt < 2.0
    resultados.append(("1. Hardware & Auto-Adaptação", ok1, f"{dt}s", "deepseek-r1-1.5b | ctx=2048 | threads=4"))
    print(f"[Pilar 1 - {dt}s] {'PASSOU' if ok1 else 'FALHOU'}: perfil detectado corretamente.")

    # PILAR 2: Pró-atividade (Pulso + Ação Armada)
    dt, r2 = _post_chat("pulso")
    pulso_api = _get_json("/kael/pulso")
    ctx = ler_contexto()
    ok2 = bool(pulso_api.get("ok")) and isinstance(ctx.get("acao_pendente"), dict) and dt < 2.0
    resultados.append(("2. Pró-atividade (Pulso)", ok2, f"{dt}s", f"Ação armada: {ctx.get('acao_pendente', {}).get('tipo')}"))
    print(f"[Pilar 2 - {dt}s] {'PASSOU' if ok2 else 'FALHOU'}: sugestão proativa armada no contexto.")

    # PILAR 3: Autonomia Encadeada (Cancelamento 'não' + Preparo + Confirmação 'sim')
    dt_nao, r_nao = _post_chat("não")
    limpou = "acao_pendente" not in ler_contexto()
    dt_prep, r_prep = _post_chat("preparar projeto")
    rep_prep = r_prep.get("reply", "")
    ok3 = limpou and ("APROVADA" in rep_prep or "sem erros sintáticos" in rep_prep) and ("acao_pendente" in ler_contexto())
    limpar_acao_pendente()  # Evita duplicar tarefa na fila do PC durante o teste
    resultados.append(("3. Autonomia & Encadeamento", ok3, f"{dt_nao + dt_prep:.2f}s", "Cancelamento 'não' + pipeline validado"))
    print(f"[Pilar 3 - {dt_nao + dt_prep:.2f}s] {'PASSOU' if ok3 else 'FALHOU'}: fluxo 'não' -> 'preparar projeto' validado.")

    # PILAR 4: Memória Permanente & Consciência Semântica
    regra_teste = "no Ecos de Aethelgard o FastTravelService exige desbloqueio de santuario antes do teleporte"
    dt_apr, r_apr = _post_chat(f"aprenda que {regra_teste}")
    bloco_prompt = montar_bloco_consciencia_prompt("como implementar teleporte no FastTravelService do Ecos de Aethelgard?")
    ok4 = ("Aprendido" in r_apr.get("reply", "")) and ("santuario" in bloco_prompt.lower()) and ("MountService.lua" in bloco_prompt)
    resultados.append(("4. Memória & Consciência Semântica", ok4, f"{dt_apr}s", "Regra SQLite + índice Luau injetados"))
    print(f"[Pilar 4 - {dt_apr}s] {'PASSOU' if ok4 else 'FALHOU'}: regra salva e cruzada com MountService.lua.")

    # PILAR 5: Inteligência Contextual Real no Motor Local (deepseek-r1-1.5b)
    print("\n[Pilar 5] Acordando motor local 8080 (deepseek-r1-1.5b) para raciocínio contextual...")
    dt_ia, r_ia = _post_chat(
        "Com base nas regras que você conhece do Ecos de Aethelgard e nos arquivos já criados no projeto, "
        "explique em 3 tópicos curtos como o FastTravelService deve interagir com o MountService.",
        motor="local",
        timeout=120,
    )
    rep_ia = r_ia.get("reply", "")
    sem_vazamento_think = "<think>" not in rep_ia and "</think>" not in rep_ia
    citou_contexto = any(k in rep_ia.lower() for k in ("knit", "strict", "santu", "mount"))
    ok5 = sem_vazamento_think and citou_contexto and len(rep_ia) > 60
    resultados.append(("5. Inteligência Local (R1-1.5B)", ok5, f"{dt_ia}s", f"Resposta limpa ({len(rep_ia)} chars), sem <think>"))
    print(f"[Pilar 5 - {dt_ia}s] {'PASSOU' if ok5 else 'FALHOU'}:")
    print("--- Resposta do Kael (R1-1.5B) ---")
    print(rep_ia)
    print("----------------------------------\n")

    # PILAR 6: Auto-hibernação de RAM (Watchdog 15s)
    print("[Pilar 6] Aguardando 18s para validar auto-hibernação do motor 8080...")
    time.sleep(18)
    st_final = status_llama()
    ram_final = _ram_livre_mb()
    ok6 = st_final.get("estado") == "DORMINDO"
    resultados.append(("6. Auto-Hibernação (Economia RAM)", ok6, "18s", f"Estado={st_final.get('estado')} | RAM livre={ram_final} MB"))
    print(f"[Pilar 6] {'PASSOU' if ok6 else 'FALHOU'}: Motor 8080={st_final.get('estado')} | RAM livre={ram_final} MB\n")

    print("=== BOLETIM FINAL DE AUTONOMIA E INTELIGÊNCIA ===")
    aprovados = sum(1 for _, ok, _, _ in resultados if ok)
    for nome, ok, tempo, detalhe in resultados:
        status_txt = "OK" if ok else "FALHA"
        print(f"[{status_txt}] {nome:<34} | {tempo:<7} | {detalhe}")
    print(f"\nPontuação geral: {aprovados}/{len(resultados)} pilares aprovados.")


if __name__ == "__main__":
    rodar_bateria()
