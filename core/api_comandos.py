from pathlib import Path


def _kael_testar_apis_rapido() -> str:
    """Delega o health check ao core.api_manager."""
    try:
        from core.api_manager import testar_todas_as_apis
        return testar_todas_as_apis()
    except Exception as exc:
        return f"Erro no health check: {exc}"


def _kael_add_api(args: str) -> str:
    """Adiciona/atualiza API: /add_api <provider> <chave> [modelo]"""
    import json as _j
    partes = args.strip().split()
    if len(partes) < 2:
        return "Uso: `/add_api <provider> <api_key> [modelo]`"
    nome = partes[0].lower()
    chave = partes[1]
    modelo = partes[2] if len(partes) > 2 else None

    cfg_path = Path.home() / "Kael_ia" / "config_apis.json"
    cfg = _j.loads(cfg_path.read_text(encoding="utf-8"))
    cfg.setdefault("providers", {})[nome] = cfg["providers"].get(nome, {})
    prov = cfg["providers"][nome]
    prov["api_key"] = chave

    defaults = {
        "gemini":     ("https://generativelanguage.googleapis.com/v1beta/openai/", "gemini-2.5-flash"),
        "groq":       ("https://api.groq.com/openai/v1", "llama-3.3-70b-versatile"),
        "deepseek":   ("https://api.deepseek.com/v1", "deepseek-v4-flash"),
        "openai":     ("https://api.openai.com/v1", "gpt-4o-mini"),
        "openrouter": ("https://openrouter.ai/api/v1", "anthropic/claude-3.5-haiku"),
    }
    if nome in defaults:
        prov.setdefault("base_url", defaults[nome][0])
        prov["model"] = modelo or defaults[nome][1]

    cfg_path.write_text(_j.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    cfg_path.chmod(0o600)
    return f"✅ API `{nome}` salva (modelo `{prov.get('model')}`, chave ...{chave[-4:]})."


def _kael_tentar_salvar_api(msg: str) -> str | None:
    import re as _r
    try:
        from core.api_manager import salvar_api, detectar_chave_por_prefixo
        from core.validador_chave import validar_chave as _validar
    except Exception as exc:
        return f"⚠ Nao consegui carregar api_manager: {exc}"

    _modelo_custom = None
    _m_modelo = _r.search(r"modelo\s+(\S+)", msg, _r.I)
    if _m_modelo:
        _modelo_custom = _m_modelo.group(1).strip()
        msg = msg[:_m_modelo.start()] + msg[_m_modelo.end():]

    def _salvar(prov, chave):
        ok, status = _validar(prov, chave)
        if not ok:
            return f"⚠ Chave rejeitada por {prov} ({status}). Nao salvei."
        try:
            res = salvar_api(prov, chave, _modelo_custom)
        except ValueError as exc:
            return f"⚠ Nao salvei: {exc}"
        extra = f" (validacao: {status})"
        if _modelo_custom:
            extra += f" (modelo: {_modelo_custom})"
        return res + extra

    # Formato 1: "salvar api do groq: gsk_abc"  ou  "salvar api groq = gsk_abc"
    m = _r.search(
        r"salv[ae]r?\s+(?:a\s+)?(?:minha\s+)?api\s+(?:do|de|da|para|pro)?\s*"
        r"([a-z0-9_\-]+)\s*[:=]\s*(\S+)",
        msg, _r.I,
    )
    if m:
        prov, chave = m.group(1), m.group(2)
        try:
            return _salvar(prov, chave)
        except ValueError as exc:
            return f"⚠ Não salvei: {exc}"

    # Formato 2: "minha chave da openai é sk-proj-abc"
    m = _r.search(
        r"minha\s+chave\s+(?:da|do|de)?\s*([a-z0-9_\-]+)\s+(?:é|e|eh)\s+(\S+)",
        msg, _r.I,
    )
    if m:
        prov, chave = m.group(1), m.group(2)
        try:
            return _salvar(prov, chave)
        except ValueError as exc:
            return f"⚠ Não salvei: {exc}"

    # Formato 3: "salvar chave sk-proj-abc"  (auto-detecta provedor)
    m = _r.search(r"salv[ae]r?\s+(?:a\s+)?chave\s+(\S{15,})", msg, _r.I)
    if m:
        chave = m.group(1)
        prov = detectar_chave_por_prefixo(chave)
        if prov:
            try:
                return _salvar(prov, chave) + f"\n   (provedor detectado pelo prefixo `{chave[:6]}...`)"
            except ValueError as exc:
                return f"⚠ Não salvei: {exc}"
        else:
            return ("⚠ Não identifiquei o provedor pelo prefixo. "
                    "Use: `salvar api <provedor>: <chave>`")

    # Formato 4: "adicionar groq gsk_abc"
    m = _r.search(r"(?:adicion[ae]r?|incluir?)\s+(?:a\s+)?api\s+(?:do|de)?\s*([a-z0-9_\-]+)\s+(\S+)", msg, _r.I)
    if m:
        prov, chave = m.group(1), m.group(2)
        try:
            return _salvar(prov, chave)
        except ValueError as exc:
            return f"⚠ Não salvei: {exc}"

    return None
