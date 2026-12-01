#!/usr/bin/env python3
"""Benchmark do wake-on-demand do llama-server no Kael."""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

try:
    import requests
except ImportError:
    sys.exit("Falta 'requests'. Rode: pip install requests")

API_KAEL = "http://127.0.0.1:8000/chat/stream"
API_LLAMA = "http://127.0.0.1:8080"
IDLE_S = int(os.environ.get("KAEL_LLAMA_IDLE_SECONDS") or "90")


# ---------- helpers ----------

def color(txt, cor):
    cores = {"verde": "\033[92m", "amarelo": "\033[93m", "vermelho": "\033[91m",
             "azul": "\033[94m", "cinza": "\033[90m", "fim": "\033[0m"}
    return f"{cores.get(cor, '')}{txt}{cores['fim']}"


def llama_vivo():
    """True se há processo llama-server real (não zumbi)."""
    try:
        out = subprocess.check_output(["pgrep", "-af", "llama-server"], text=True)
    except subprocess.CalledProcessError:
        return False
    for linha in out.strip().splitlines():
        if "<defunct>" in linha:
            continue
        if "llama-server" in linha:
            return True
    return False


def ram_llama_mb():
    """RSS em MB do llama-server, 0 se não estiver rodando."""
    try:
        pids = subprocess.check_output(["pgrep", "-f", "llama-server"], text=True).split()
    except subprocess.CalledProcessError:
        return 0.0
    total = 0.0
    for pid in pids:
        try:
            rss_kb = int(open(f"/proc/{pid}/status").read().split("VmRSS:")[1].split()[0])
            total += rss_kb / 1024.0
        except Exception:
            pass
    return total


def ram_api_mb():
    try:
        pids = subprocess.check_output(["pgrep", "-f", "api_server.py"], text=True).split()
    except subprocess.CalledProcessError:
        return 0.0
    total = 0.0
    for pid in pids:
        try:
            rss_kb = int(open(f"/proc/{pid}/status").read().split("VmRSS:")[1].split()[0])
            total += rss_kb / 1024.0
        except Exception:
            pass
    return total


def health_llama():
    """Tempo até /health responder 200, ou None se falhar."""
    try:
        t0 = time.time()
        r = requests.get(f"{API_LLAMA}/health", timeout=1)
        if r.status_code == 200:
            return time.time() - t0
    except Exception:
        pass
    return None


def chamar_kael(msg, timeout=300):
    """Faz um request completo ao Kael medindo tempo total e primeiros bytes."""
    payload = {"message": msg}
    t0 = time.time()
    t_primeiro = None
    texto = ""
    try:
        with requests.post(API_KAEL, json=payload, stream=True, timeout=timeout) as r:
            r.raise_for_status()
            for linha in r.iter_lines(decode_unicode=True):
                if t_primeiro is None and linha:
                    t_primeiro = time.time() - t0
                if linha and linha.startswith("data:"):
                    try:
                        evt = json.loads(linha[5:].strip())
                        if evt.get("type") == "content":
                            texto += evt.get("text", "")
                    except Exception:
                        pass
    except Exception as exc:
        return None, None, f"ERRO: {exc}"
    return time.time() - t0, t_primeiro, texto.strip()[:120]


def esperar_ate_dormir(max_s=180, verbose=True):
    """Espera o llama-server desaparecer. Retorna segundos até dormir."""
    t0 = time.time()
    while time.time() - t0 < max_s:
        if not llama_vivo():
            return time.time() - t0
        if verbose:
            print(color(f"   ...ainda vivo ({time.time()-t0:.0f}s)", "cinza"))
        time.sleep(5)
    return None


def barra():
    print(color("─" * 60, "cinza"))


# ---------- fases ----------

def fase_0_estado_inicial():
    barra()
    print(color("FASE 0 — Estado inicial", "azul"))
    vivo = llama_vivo()
    ram_l = ram_llama_mb()
    ram_a = ram_api_mb()
    print(f"  llama-server: {color('VIVO' if vivo else 'DORMENTE', 'amarelo' if vivo else 'verde')}")
    print(f"  RAM llama:   {ram_l:.0f} MB")
    print(f"  RAM kael:    {ram_a:.0f} MB")
    if vivo:
        print(color("  ⚠ Já está acordado — matando para começar teste limpo...", "amarelo"))
        subprocess.run(["pkill", "-f", "llama-server"], capture_output=True)
        time.sleep(2)
    return {"vivo": vivo, "ram_l": ram_l, "ram_a": ram_a}


def fase_1_cold_start():
    barra()
    print(color("FASE 1 — Cold start (primeira mensagem, modelo dormindo)", "azul"))
    t_total, t_primeiro, preview = chamar_kael("diga apenas: ok", timeout=300)
    if t_total is None:
        print(color(f"  ✗ Falhou: {preview}", "vermelho"))
        return None
    print(f"  Resposta:      {color(preview, 'cinza')}")
    print(f"  Tempo total:   {color(f'{t_total:.2f}s', 'amarelo')}")
    if t_primeiro:
        print(f"  1º byte em:    {t_primeiro:.2f}s")
    time.sleep(1)
    print(f"  RAM llama:     {ram_llama_mb():.0f} MB")
    print(f"  llama vivo?    {color('SIM', 'amarelo') if llama_vivo() else color('NÃO', 'vermelho')}")
    return t_total


def fase_2_warm():
    barra()
    print(color("FASE 2 — Warm (segunda mensagem, modelo já carregado)", "azul"))
    t_total, t_primeiro, preview = chamar_kael("diga apenas: ok", timeout=120)
    if t_total is None:
        print(color(f"  ✗ Falhou: {preview}", "vermelho"))
        return None
    print(f"  Resposta:      {color(preview, 'cinza')}")
    print(f"  Tempo total:   {color(f'{t_total:.2f}s', 'verde')}")
    if t_primeiro:
        print(f"  1º byte em:    {t_primeiro:.2f}s")
    print(f"  RAM llama:     {ram_llama_mb():.0f} MB")
    return t_total


def fase_3_warm_2():
    barra()
    print(color("FASE 3 — Warm consecutivo (terceira mensagem)", "azul"))
    t_total, _, preview = chamar_kael("qual seu nome?", timeout=120)
    if t_total is None:
        print(color(f"  ✗ Falhou: {preview}", "vermelho"))
        return None
    print(f"  Resposta:      {color(preview, 'cinza')}")
    print(f"  Tempo total:   {color(f'{t_total:.2f}s', 'verde')}")
    return t_total


def fase_4_idle():
    barra()
    print(color(f"FASE 4 — Aguardando idle ({IDLE_S}s) para o modelo dormir", "azul"))
    print(f"  (monitorando até 180s; você pode apertar Ctrl+C e pular)")
    t_dormir = esperar_ate_dormir(max_s=IDLE_S + 90)
    if t_dormir is None:
        print(color("  ✗ Não dormiu em tempo razoável", "vermelho"))
        return None
    print(f"  Dormiu em:     {color(f'{t_dormir:.1f}s', 'amarelo')}")
    print(f"  RAM llama:     {color(f'{ram_llama_mb():.0f} MB', 'verde')}")
    print(f"  RAM kael:      {ram_api_mb():.0f} MB")
    return t_dormir


def fase_5_cold_start_apos_idle():
    barra()
    print(color("FASE 5 — Cold start novamente (após idle)", "azul"))
    t_total, t_primeiro, preview = chamar_kael("diga apenas: ok", timeout=300)
    if t_total is None:
        print(color(f"  ✗ Falhou: {preview}", "vermelho"))
        return None
    print(f"  Resposta:      {color(preview, 'cinza')}")
    print(f"  Tempo total:   {color(f'{t_total:.2f}s', 'amarelo')}")
    if t_primeiro:
        print(f"  1º byte em:    {t_primeiro:.2f}s")
    print(f"  RAM llama:     {ram_llama_mb():.0f} MB")
    return t_total


# ---------- main ----------

def main():
    print(color("\n╔══════════════════════════════════════════════════════════╗", "azul"))
    print(color("║   BENCHMARK — Wake-on-demand do llama-server (Kael)     ║", "azul"))
    print(color("╚══════════════════════════════════════════════════════════╝", "azul"))
    print(f"  Idle configurado: {IDLE_S}s")
    print(f"  api_server:       {API_KAEL}")
    print(f"  llama-server:     {API_LLAMA}")
    print()

    # Verifica se api_server responde
    try:
        requests.post(API_KAEL, json={"message": "ping"}, stream=True, timeout=5).close()
    except Exception as exc:
        sys.exit(color(f"✗ api_server.py não está respondendo em {API_KAEL}\n  {exc}", "vermelho"))

    f0 = fase_0_estado_inicial()
    t1 = fase_1_cold_start()
    t2 = fase_2_warm()
    t3 = fase_3_warm_2()

    try:
        t4 = fase_4_idle()
    except KeyboardInterrupt:
        print(color("\n  → idle pulado por Ctrl+C", "amarelo"))
        t4 = None

    t5 = fase_5_cold_start_apos_idle() if t4 is not None else None

    # ---------- relatório ----------
    barra()
    print(color("RELATÓRIO FINAL", "azul"))
    barra()

    def linha(nome, valor, unidade="s", meta=None):
        if valor is None:
            v = color("n/a", "cinza")
        else:
            txt = f"{valor:.2f}{unidade}"
            if meta is not None:
                v = color(txt, "verde" if valor <= meta else "vermelho")
            else:
                v = color(txt, "azul")
        print(f"  {nome:<40} {v}")

    linha("Cold start (1ª msg, modelo dormindo)", t1, meta=20)
    linha("Warm (2ª msg, modelo quente)", t2, meta=10)
    linha("Warm consecutivo (3ª msg)", t3, meta=10)
    if t4 is not None:
        linha("Tempo até dormir após idle", t4, meta=IDLE_S + 15)
    if t5 is not None:
        linha("Cold start após idle (recarga)", t5, meta=20)

    barra()
    print(color("\nAnálise:", "azul"))
    if t2 and t1:
        ganho = (1 - t2 / t1) * 100
        print(f"  • Warm é {color(f'{ganho:.0f}%', 'verde')} mais rápido que cold")
    if t1 and t1 > 25:
        print(color("  ⚠ cold start lento (>25s) — modelo grande ou RAM apertada", "amarelo"))
    if t2 and t2 > 12:
        print(color("  ⚠ warm lento (>12s) — considere reduzir contexto (-c)", "amarelo"))
    if t4 and t4 > IDLE_S + 20:
        print(color("  ⚠ dormiu muito depois do previsto — timer pode estar travado", "amarelo"))
    if t5 and t1 and abs(t5 - t1) > 5:
        print(color("  ⚠ cold start inconsistente — investigar cache/IO", "amarelo"))

    print(color("\nRAM fora do uso:", "azul"))
    print(f"  • api_server:  {ram_api_mb():.0f} MB (sempre ativo)")
    print(f"  • llama-server: {ram_llama_mb():.0f} MB (agora)")


if __name__ == "__main__":
    main()
