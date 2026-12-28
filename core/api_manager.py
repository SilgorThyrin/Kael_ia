"""Gerenciador de APIs de LLM cloud — health check + persistência segura."""
from __future__ import annotations
import json
import pathlib
import time
import requests

CFG_PATH = pathlib.Path.home() / "Kael_ia" / "config_apis.json"

# Modelos padrão por provedor (atualizados para 2026)
DEFAULTS = {
    "gemini":     ("https://generativelanguage.googleapis.com/v1beta/openai/", "gemini-3.5-flash"),
    "groq":       ("https://api.groq.com/openai/v1", "llama-3.3-70b-versatile"),
    "deepseek":   ("https://api.deepseek.com/v1", "deepseek-v4-flash"),
    "openai":     ("https://api.openai.com/v1", "gpt-4o-mini"),
    "openrouter": ("https://openrouter.ai/api/v1", "google/gemma-4-26b-a4b-it:free"),
    "mistral":    ("https://api.mistral.ai/v1", "mistral-small-latest"),
    "cerebras":   ("https://api.cerebras.ai/v1", "llama-3.3-70b"),
    "cohere":     ("https://api.cohere.com/compatibility/v1", "command-r-plus-08-2024"),
    "nvidia":     ("https://integrate.api.nvidia.com/v1", "meta/llama-3.3-70b-instruct"),
}


def _load() -> dict:
    if not CFG_PATH.exists():
        return {"provider_padrao": "gemini", "providers": {}}
    try:
        return json.loads(CFG_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {"provider_padrao": "gemini", "providers": {}}


def _save(cfg: dict) -> None:
    CFG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        CFG_PATH.chmod(0o600)
    except Exception:
        pass


def salvar_api(provedor: str, chave: str, modelo: str | None = None) -> str:
    """Salva/atualiza uma API. Levanta ValueError se inválido."""
    provedor = (provedor or "").strip().lower()
    chave = (chave or "").strip()

    if not provedor:
        raise ValueError("Provedor vazio.")
    if not chave or len(chave) < 10:
        raise ValueError(f"Chave muito curta ({len(chave)} chars). Cole a chave completa.")
    if " " in chave:
        raise ValueError("Chave contém espaço — verifique se colou certo.")

    cfg = _load()
    cfg.setdefault("providers", {})
    cfg["providers"].setdefault(provedor, {})

    prov = cfg["providers"][provedor]
    prov["api_key"] = chave

    if provedor in DEFAULTS:
        base, modelo_padrao = DEFAULTS[provedor]
        prov.setdefault("base_url", base)
        prov["model"] = modelo or prov.get("model") or modelo_padrao
    elif modelo:
        prov["model"] = modelo

    _save(cfg)
    final = chave[-4:] if len(chave) >= 4 else "***"
    return (
        f"✅ API `{provedor}` salva\n"
        f"   modelo: `{prov.get('model', '?')}`\n"
        f"   chave:  `...{final}` (total {len(chave)} chars)\n"
        f"   arquivo: `{CFG_PATH}`"
    )


def listar_apis() -> str:
    cfg = _load()
    if not cfg.get("providers"):
        return "Nenhum provedor configurado."
    linhas = [f"📋 Provedores configurados (padrão: `{cfg.get('provider_padrao', '?')}`)", ""]
    for nome, p in cfg["providers"].items():
        chave = p.get("api_key", "")
        if chave and "COLOQUE" not in chave:
            final = chave[-4:] if len(chave) >= 4 else "***"
            linhas.append(f"• `{nome:10}` ✓  modelo=`{p.get('model', '?'):30}` chave=...{final}")
        else:
            linhas.append(f"• `{nome:10}` ⚪  modelo=`{p.get('model', '?'):30}` sem chave")
    return "\n".join(linhas)


def testar_todas_as_apis() -> str:
    cfg = _load()
    linhas = ["🔍 **Health Check de APIs**", ""]
    saudaveis: list[tuple[str, float]] = []
    falhas = 0

    for nome, prov in cfg.get("providers", {}).items():
        chave = prov.get("api_key", "")
        if not chave or "COLOQUE" in chave:
            linhas.append(f"• `{nome:10}` ⚪ sem chave")
            continue

        url = prov["base_url"].rstrip("/") + "/chat/completions"
        t0 = time.time()
        try:
            r = requests.post(
                url,
                headers={"Authorization": f"Bearer {chave}", "Content-Type": "application/json"},
                json={"model": prov["model"],
                      "messages": [{"role": "user", "content": "ok"}],
                      "max_tokens": 3},
                timeout=15,
            )
            lat = time.time() - t0
            if r.status_code == 200:
                saudaveis.append((nome, lat))
                linhas.append(f"• `{nome:10}` ✅ OK ({lat:.2f}s) — `{prov['model']}`")
            else:
                falhas += 1
                # Extrai mensagem de erro se possível
                err = ""
                try:
                    err = r.json().get("error", {}).get("message", "")[:80]
                except Exception:
                    err = r.text[:80]
                linhas.append(f"• `{nome:10}` ❌ HTTP {r.status_code} — `{err}`")
        except requests.Timeout:
            falhas += 1
            linhas.append(f"• `{nome:10}` ⏱ timeout (>15s)")
        except Exception as exc:
            falhas += 1
            linhas.append(f"• `{nome:10}` ❌ {type(exc).__name__}: {str(exc)[:60]}")

    linhas.append("")
    if saudaveis:
        nome_rapido, lat_rapido = min(saudaveis, key=lambda x: x[1])
        linhas.append(f"⚡ **Mais rápido:** `{nome_rapido}` ({lat_rapido:.2f}s)")
        linhas.append(f"✅ {len(saudaveis)} saudável(is) | ❌ {falhas} com erro")
    else:
        linhas.append("⚠ Nenhum provedor saudável — configure ao menos uma chave.")
    return "\n".join(linhas)


def detectar_chave_por_prefixo(chave: str) -> str | None:
    """Detecta o provedor só pelo prefixo da chave."""
    c = (chave or "").strip()
    # Ordem importa: prefixos mais específicos primeiro
    if c.startswith("sk-or-v1-"):     return "openrouter"   # ← ANTES de sk-
    if c.startswith("sk-ant-"):       return "openai"       # ← ANTES de sk-
    if c.startswith("sk-proj-"):      return "openai"
    if c.startswith("sk-"):           return "openai"
    if c.startswith("gsk_"):          return "groq"
    if c.startswith("mstrl_"):        return "mistral"      # ← Mistral 2026
    if c.startswith("csk-"):          return "cerebras"
    if c.startswith("AIza"):          return "gemini"
    if c.startswith("AQ."):           return "gemini"
    if c.startswith("pplx-"):         return "perplexity"
    if c.startswith("nvapi-"):        return "nvidia"       # ← NVIDIA NIM
    return None


def _listar_modelos_do_provider(nome: str, prov: dict) -> list[str]:
    """Retorna a lista de IDs de modelos disponíveis para o provedor."""
    chave = prov.get("api_key", "")
    if not chave or "COLOQUE" in chave:
        return []
    base = prov["base_url"].rstrip("/")

    # Gemini tem endpoint próprio (não é OpenAI-compatível para listagem)
    if nome == "gemini":
        # A chave Gemini vai na query string
        try:
            r = requests.get(
                f"{base}/models",
                params={"key": chave},
                timeout=10,
            )
            if r.status_code == 200:
                data = r.json()
                return [m["name"].replace("models/", "") for m in data.get("models", [])]
            return []
        except Exception:
            return []

    # Padrão OpenAI-compatível (Groq, Mistral, Nvidia, OpenRouter, OpenAI)
    try:
        r = requests.get(
            f"{base}/models",
            headers={"Authorization": f"Bearer {chave}"},
            timeout=10,
        )
        if r.status_code == 200:
            data = r.json()
            # Mistral usa "data" com "id"; OpenRouter também
            itens = data.get("data", []) if isinstance(data, dict) else []
            return [m.get("id") for m in itens if m.get("id")]
        return []
    except Exception:
        return []


def _testar_um_modelo(nome: str, prov: dict, modelo_id: str) -> dict:
    """Testa um único modelo e retorna status classificado."""
    chave = prov.get("api_key", "")
    base = prov["base_url"].rstrip("/")
    url = f"{base}/chat/completions"

    headers = {
        "Authorization": f"Bearer {chave}",
        "Content-Type": "application/json",
    }

    # Gemini no endpoint OpenAI usa Authorization Bearer
    if nome == "gemini":
        headers = {"Authorization": f"Bearer {chave}", "Content-Type": "application/json"}

    t0 = time.time()
    try:
        r = requests.post(
            url,
            headers=headers,
            json={
                "model": modelo_id,
                "messages": [{"role": "user", "content": "ok"}],
                "max_tokens": 3,
            },
            timeout=20,
        )
        lat = time.time() - t0

        if r.status_code == 200:
            return {"modelo": modelo_id, "status": "OK", "latencia": lat}
        elif r.status_code == 404:
            return {"modelo": modelo_id, "status": "404 (não existe)", "latencia": lat}
        elif r.status_code == 429:
            return {"modelo": modelo_id, "status": "429 (rate limit)", "latencia": lat}
        elif r.status_code == 503:
            return {"modelo": modelo_id, "status": "503 (sobrecarga)", "latencia": lat}
        elif r.status_code == 401:
            return {"modelo": modelo_id, "status": "401 (chave inválida)", "latencia": lat}
        elif r.status_code == 402:
            return {"modelo": modelo_id, "status": "402 (sem crédito)", "latencia": lat}
        elif r.status_code == 410:
            return {"modelo": modelo_id, "status": "410 (removido)", "latencia": lat}
        else:
            return {"modelo": modelo_id, "status": f"HTTP {r.status_code}", "latencia": lat}
    except requests.Timeout:
        return {"modelo": modelo_id, "status": "timeout (sobrecarga?)", "latencia": 20.0}
    except Exception as exc:
        return {"modelo": modelo_id, "status": f"erro ({type(exc).__name__})", "latencia": time.time() - t0}


def testar_todos_modelos(limite_por_provider: int = 8) -> str:
    """Lista e testa todos os modelos de cada provedor configurado."""
    cfg = _load()
    linhas = ["🧪 **Teste completo de modelos por provedor**", ""]
    resumo_geral = []

    for nome, prov in cfg.get("providers", {}).items():
        chave = prov.get("api_key", "")
        if not chave or "COLOQUE" in chave:
            continue

        modelos = _listar_modelos_do_provider(nome, prov)
        if not modelos:
            linhas.append(f"### `{nome}` — não foi possível listar modelos (chave inválida ou endpoint indisponível)")
            linhas.append("")
            continue

        # Limita para não sobrecarregar
        modelos_teste = modelos[:limite_por_provider]
        linhas.append(f"### `{nome}` — testando {len(modelos_teste)} de {len(modelos)} modelos")
        linhas.append("")

        resultados = []
        for mod in modelos_teste:
            res = _testar_um_modelo(nome, prov, mod)
            resultados.append(res)
            status_emoji = "✅" if res["status"] == "OK" else "❌"
            lat_str = f"{res['latencia']:.2f}s" if res["latencia"] < 10 else ">10s"
            linhas.append(f"• `{mod}`: {status_emoji} {res['status']} ({lat_str})")

        # Conta sobrecargas vs modelo inexistente
        sobrecargas = sum(1 for r in resultados if "429" in r["status"] or "503" in r["status"] or "timeout" in r["status"])
        inexistentes = sum(1 for r in resultados if "404" in r["status"] or "410" in r["status"])
        ok_count = sum(1 for r in resultados if r["status"] == "OK")

        resumo_geral.append((nome, ok_count, sobrecargas, inexistentes))
        linhas.append("")

    # Resumo final
    linhas.append("---")
    linhas.append("📊 **Resumo**")
    for nome, ok, sob, inex in resumo_geral:
        partes = [f"{ok} ok"]
        if sob:
            partes.append(f"{sob} sobrecarregado(s)")
        if inex:
            partes.append(f"{inex} inexistente(s)")
        linhas.append(f"• `{nome}`: {', '.join(partes)}")

    return "\n".join(linhas)
