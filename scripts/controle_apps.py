import json, os, re, subprocess, time
from typing import Dict, List, Optional

BASE_DIR = os.path.expanduser("~/Kael_ia")
DATA_DIR = os.path.join(BASE_DIR, "data")
CACHE_APPS_ANDROID = os.path.join(DATA_DIR, "apps_android.json")
FILA_PC_PATH = os.path.join(DATA_DIR, "fila_pc.json")

ALIASES_ANDROID = {
    "whatsapp": "com.whatsapp",
    "whatsapp_business": "com.whatsapp.w4b",
    "youtube": "com.google.android.youtube",
    "chrome": "com.android.chrome",
    "navegador": "com.android.chrome",
    "samsung_internet": "com.sec.android.app.sbrowser",
    "mexc": "com.mexcpro.client",
    "roblox": "com.roblox.client",
    "github": "com.github.android",
    "discord": "com.discord",
    "telegram": "org.telegram.messenger",
    "spotify": "com.spotify.music",
    "configuracoes": "com.android.settings",
    "ajustes": "com.android.settings",
    "camera": "com.sec.android.app.camera",
    "galeria": "com.sec.android.gallery3d",
    "arquivos": "com.sec.android.app.myfiles",
    "calculadora": "com.sec.android.app.popupcalculator",
    "relogio": "com.sec.android.app.clockpackage",
    "galaxy_wearable": "com.samsung.android.app.watchmanager",
    "acode": "com.foxdebug.acodefree",
    "termux": "com.termux",
    "gmail": "com.google.android.gm",
    "maps": "com.google.android.apps.maps",
    "caixa": "br.com.gabba.Caixa",
}

COMANDOS_PC_PERMITIDOS = {
    "roblox_studio": {"acao": "abrir_app", "alvo": "RobloxStudioBeta.exe", "descricao": "Abrir Roblox Studio no PC"},
    "vscode": {"acao": "abrir_app", "alvo": "Code.exe", "descricao": "Abrir Visual Studio Code no PC"},
    "navegador": {"acao": "abrir_app", "alvo": "chrome.exe", "descricao": "Abrir Google Chrome no PC"},
    "sincronizar_aethelgard": {"acao": "sync_projeto", "alvo": "Ecos_de_Aethelgard", "descricao": "Sincronizar scripts Luau de Ecos de Aethelgard"},
}

def _garantir_diretorios() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(FILA_PC_PATH):
        with open(FILA_PC_PATH, "w", encoding="utf-8") as f:
            json.dump({"comandos": []}, f, ensure_ascii=False, indent=2)

def _coletar_pacotes_pm(incluir_sistema: bool = True) -> List[str]:
    pacotes: List[str] = []
    flags = [] if incluir_sistema else ["-3"]
    comandos_pkg = [
        ["cmd", "package", "list", "packages", *flags],
        ["pm", "list", "packages", *flags],
    ]
    for cmd in comandos_pkg:
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=8, check=False)
            if res.stdout:
                for linha in res.stdout.splitlines():
                    linha = linha.strip()
                    if linha.startswith("package:"):
                        pkg = linha.replace("package:", "", 1).strip()
                        if pkg and pkg not in pacotes:
                            pacotes.append(pkg)
                if pacotes:
                    return sorted(pacotes)
        except Exception:
            continue
    return sorted(pacotes)


def descobrir_apps_celular(filtro: str = "") -> Dict:
    """Busca pacotes no celular usando cmd package / pm e filtra por termo opcional."""
    _garantir_diretorios()
    termo = (filtro or "").strip().lower()
    pacotes = _coletar_pacotes_pm(incluir_sistema=True)
    if not pacotes:
        pacotes = _coletar_pacotes_storage()

    if pacotes:
        payload = {
            "ok": True,
            "origem": "cmd_package_list",
            "atualizado_em": int(time.time()),
            "total": len(pacotes),
            "pacotes": pacotes,
        }
        try:
            with open(CACHE_APPS_ANDROID, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
    else:
        dados_cache = listar_apps_android(forcar_atualizacao=False)
        pacotes = dados_cache.get("pacotes", [])

    filtrados = [p for p in pacotes if (not termo or termo in p.lower())]
    return {
        "ok": True,
        "filtro": filtro,
        "total_encontrados": len(filtrados),
        "pacotes": filtrados[:60],
    }


def descobrir_apps_pc(filtro: str = "") -> Dict:
    """Localiza executáveis/atalhos conhecidos ou acessíveis do PC."""
    termo = (filtro or "").strip().lower()
    achados: List[str] = []

    for chave, spec in COMANDOS_PC_PERMITIDOS.items():
        alvo = str(spec.get("alvo") or "")
        desc = f"{chave} -> {alvo} ({spec.get('descricao', '')})"
        if not termo or termo in desc.lower():
            achados.append(desc)

    pastas_pc = [
        Path("/mnt/c/Program Files"),
        Path("/mnt/c/Program Files (x86)"),
        Path.home() / "Desktop",
        Path.home() / "Downloads",
    ]
    for pasta in pastas_pc:
        if not pasta.exists() or not pasta.is_dir():
            continue
        try:
            for raiz, _, arquivos in os.walk(pasta):
                if Path(raiz).relative_to(pasta).parts and len(Path(raiz).relative_to(pasta).parts) > 2:
                    continue
                for arq in arquivos:
                    if arq.lower().endswith((".exe", ".lnk", ".bat", ".cmd")):
                        if not termo or termo in arq.lower():
                            achados.append(str(Path(raiz) / arq))
                            if len(achados) >= 40:
                                break
                if len(achados) >= 40:
                    break
        except Exception:
            continue

    return {
        "ok": True,
        "filtro": filtro,
        "total_encontrados": len(achados),
        "itens": achados[:40],
    }


def _coletar_pacotes_storage() -> List[str]:
    encontrados = set(ALIASES_ANDROID.values())
    for base in ("/sdcard/Android/data", "/sdcard/Android/media", "/storage/emulated/0/Android/data", "/storage/emulated/0/Android/media"):
        try:
            if os.path.isdir(base):
                for item in os.listdir(base):
                    if "." in item and not item.startswith("."):
                        encontrados.add(item.strip())
        except Exception:
            continue
    return sorted(encontrados)

def listar_apps_android(forcar_atualizacao: bool = False) -> Dict:
    _garantir_diretorios()
    if not forcar_atualizacao and os.path.exists(CACHE_APPS_ANDROID):
        try:
            with open(CACHE_APPS_ANDROID, "r", encoding="utf-8") as f:
                dados = json.load(f)
                if dados.get("pacotes"):
                    return dados
        except Exception:
            pass
    origem = "pm"
    pacotes = _coletar_pacotes_pm()
    if not pacotes:
        origem = "storage_e_aliases"
        pacotes = _coletar_pacotes_storage()
    else:
        pacotes = sorted(set(pacotes) | set(ALIASES_ANDROID.values()))
    payload = {"ok": True, "origem": origem, "atualizado_em": int(time.time()), "total": len(pacotes), "pacotes": pacotes}
    with open(CACHE_APPS_ANDROID, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return payload

def resolver_pacote_android(nome_ou_pacote: str) -> Optional[str]:
    termo_raw = nome_ou_pacote.strip().lower().replace(" ", "_")
    termo = re.sub(r"[^a-zA-Z0-9._-]", "", termo_raw)
    if not termo:
        return None
    if termo in ALIASES_ANDROID:
        return ALIASES_ANDROID[termo]
    if "." in termo and not termo.startswith("."):
        return termo
    dados = listar_apps_android(forcar_atualizacao=False)
    for pkg in dados.get("pacotes", []):
        if termo in pkg.lower():
            return pkg
    return None


INTENTS_ESPECIAIS = {
    "calculadora": [
        ["am", "start", "--user", "0", "-a", "android.intent.action.MAIN", "-c", "android.intent.category.APP_CALCULATOR"],
        ["am", "start", "--user", "0", "-a", "android.intent.action.VIEW", "-d", "calculator://"],
    ],
    "camera": [
        ["am", "start", "--user", "0", "-a", "android.media.action.IMAGE_CAPTURE"],
    ],
    "configuracoes": [
        ["am", "start", "--user", "0", "-a", "android.settings.SETTINGS"],
    ],
    "ajustes": [
        ["am", "start", "--user", "0", "-a", "android.settings.SETTINGS"],
    ],
}

PALAVRAS_CHAVE_APP = {
    "calculadora": ["calc", "calculator", "popupcalculator"],
    "camera": ["camera"],
    "galeria": ["gallery", "photos", "fotos"],
    "arquivos": ["myfiles", "files", "arquivo"],
    "relogio": ["clock", "alarm", "relogio"],
    "navegador": ["chrome", "browser", "sbrowser", "brave", "firefox", "opera"],
}


def _resolver_por_palavra_chave(termo_limpo: str) -> Optional[str]:
    candidatos = PALAVRAS_CHAVE_APP.get(termo_limpo, [termo_limpo])
    dados = listar_apps_android(forcar_atualizacao=False)
    for pkg in dados.get("pacotes", []):
        p_low = pkg.lower()
        if any(c and c in p_low for c in candidatos):
            return pkg
    return None


def _tentar_comandos_android(comandos: List[List[str]], pacote: str = "") -> Optional[Dict]:
    for cmd in comandos:
        try:
            exec_res = subprocess.run(cmd, capture_output=True, text=True, timeout=8, check=False)
            saida = (exec_res.stdout + "\n" + exec_res.stderr).strip()
            if exec_res.returncode == 0 and "Error:" not in saida and "Exception" not in saida:
                return {
                    "ok": True,
                    "plataforma": "android",
                    "pacote": pacote or "intent",
                    "metodo": cmd[0],
                    "mensagem": f"Aplicativo {pacote or cmd[1]} iniciado no Android.",
                }
        except Exception:
            continue
    return None


def abrir_app_android(nome_ou_pacote: str) -> Dict:
    chave_limpa = re.sub(r"[^a-z0-9_]", "", (nome_ou_pacote or "").strip().lower().replace(" ", "_"))
    pacote = resolver_pacote_android(nome_ou_pacote) or _resolver_por_palavra_chave(chave_limpa)

    if pacote:
        comandos = [
            ["am", "start", "--user", "0", "-a", "android.intent.action.MAIN", "-c", "android.intent.category.LAUNCHER", "-p", pacote],
            ["monkey", "-p", pacote, "-c", "android.intent.category.LAUNCHER", "1"],
        ]
        res_pkg = _tentar_comandos_android(comandos, pacote=pacote)
        if res_pkg:
            return res_pkg

    extras = INTENTS_ESPECIAIS.get(chave_limpa, [])
    if extras:
        res_int = _tentar_comandos_android(extras, pacote=pacote or chave_limpa)
        if res_int:
            return res_int

    if not pacote and not extras:
        return {"ok": False, "erro": f"Aplicativo '{nome_ou_pacote}' nao encontrado no dispositivo."}

    diag = diagnosticar_e_autocorrigir_app(
        nome_ou_pacote,
        erro_anterior=f"Falha inicial em '{pacote or chave_limpa}'",
    )
    if diag:
        return diag

    return {
        "ok": False,
        "pacote": pacote or chave_limpa,
        "erro": f"Dispositivo bloqueou ou nao encontrou atividade inicial para '{pacote or chave_limpa}'.",
    }


COMANDOS_BLOQUEADOS_RE = re.compile(
    r"(\brm\s+-rf\s+/\b|\bmkfs\b|\bdd\s+if=|\bshutdown\b|\breboot\b|\b:(){ :|:& };:)",
    re.IGNORECASE,
)


def executar_comando_shell(comando: str, timeout_s: int = 20) -> Dict:
    cmd_str = (comando or "").strip()
    if not cmd_str:
        return {"ok": False, "erro": "Comando vazio."}
    if COMANDOS_BLOQUEADOS_RE.search(cmd_str):
        return {"ok": False, "erro": "Comando bloqueado por seguranca destrutiva."}
    try:
        proc = subprocess.run(
            ["bash", "-lc", cmd_str],
            cwd=BASE_DIR,
            capture_output=True,
            text=True,
            timeout=timeout_s,
            check=False,
        )
        saida = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
        if not saida:
            saida = "Comando concluido sem saida."
        return {
            "ok": proc.returncode == 0,
            "returncode": proc.returncode,
            "saida": saida[:1800],
            "erro": saida[:600] if proc.returncode != 0 else "",
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "erro": f"Tempo limite ({timeout_s}s) excedido ao executar o comando."}
    except Exception as exc:
        return {"ok": False, "erro": str(exc) or "Erro ao executar comando."}

def enfileirar_comando_pc(chave_comando: str, payload_extra: Optional[Dict] = None) -> Dict:
    _garantir_diretorios()
    chave = chave_comando.strip().lower()
    if chave not in COMANDOS_PC_PERMITIDOS:
        return {"ok": False, "erro": f"Comando {chave_comando} nao esta na whitelist do PC.", "permitidos": list(COMANDOS_PC_PERMITIDOS.keys())}
    spec = COMANDOS_PC_PERMITIDOS[chave]
    item = {"id": f"pc_{int(time.time() * 1000)}", "criado_em": int(time.time()), "status": "pendente", "chave": chave, "acao": spec["acao"], "alvo": spec["alvo"], "descricao": spec["descricao"], "extra": payload_extra or {}}
    with open(FILA_PC_PATH, "r", encoding="utf-8") as f:
        dados = json.load(f)
    dados.setdefault("comandos", []).append(item)
    dados["comandos"] = dados["comandos"][-50:]
    with open(FILA_PC_PATH, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)
    return {"ok": True, "plataforma": "windows_pc", "item": item, "mensagem": f"Comando {spec['descricao']} enfileirado para o PC Windows."}

def listar_fila_pc(apenas_pendentes: bool = True) -> List[Dict]:
    _garantir_diretorios()
    with open(FILA_PC_PATH, "r", encoding="utf-8") as f:
        dados = json.load(f)
    comandos = dados.get("comandos", [])
    return [c for c in comandos if c.get("status") == "pendente"] if apenas_pendentes else comandos


def registrar_resultado_pc(cmd_id: str, status: str = "concluido", saida: str = "", erro: str = "") -> Dict:
    _garantir_diretorios()
    with open(FILA_PC_PATH, "r", encoding="utf-8") as f:
        dados = json.load(f)
    comandos = dados.get("comandos", [])
    alvo_item = None
    for item in comandos:
        if item.get("id") == cmd_id:
            item["status"] = "concluido" if status == "concluido" else "erro"
            item["concluido_em"] = int(time.time())
            if saida:
                item["saida"] = saida[:300]
            if erro:
                item["erro"] = erro[:300]
            alvo_item = item
            break
    if not alvo_item:
        return {"ok": False, "erro": f"Comando '{cmd_id}' não encontrado na fila."}
    with open(FILA_PC_PATH, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)
    try:
        from scripts.memoria_feedback import registrar_execucao as _reg_pc
        _reg_pc("pc_windows", alvo_item.get("chave") or cmd_id, alvo_item["status"] == "concluido", detalhe=erro or saida)
    except Exception:
        pass
    return {"ok": True, "item": alvo_item}



# === INTENTS DE AÇÃO INTERNA EM APPS ANDROID ===
import urllib.parse


def resolver_contato_whatsapp(dest: str) -> str:
    """Resolve nome de contato via termux-contact-list ou extrai dígitos se já for telefone."""
    import json, unicodedata
    dest = (dest or "").strip()
    if not dest:
        return ""
    digitos = "".join(ch for ch in dest if ch.isdigit())
    if len(digitos) >= 8:
        return digitos if digitos.startswith("55") else "55" + digitos

    def _norm(s):
        return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn").strip()

    alvo_norm = _norm(dest)
    cache_path = os.path.expanduser("~/Kael_ia/data/contatos_cache.json")
    contatos = []
    try:
        res = subprocess.run(["termux-contact-list"], capture_output=True, text=True, timeout=6)
        if res.returncode == 0 and res.stdout.strip().startswith("["):
            contatos = json.loads(res.stdout)
            open(cache_path, "w", encoding="utf-8").write(res.stdout)
    except Exception:
        pass
    if not contatos and os.path.exists(cache_path):
        try:
            contatos = json.loads(open(cache_path, encoding="utf-8").read())
        except Exception:
            contatos = []

    for c in contatos:
        nome = _norm(str(c.get("name") or ""))
        if alvo_norm == nome or alvo_norm in nome:
            num = "".join(ch for ch in str(c.get("number") or "") if ch.isdigit())
            if len(num) >= 8:
                return num if num.startswith("55") else "55" + num
    return ""

def executar_intent_android(especificacao: str) -> dict:
    """
    Formato esperado: 'musica|<app_hint>|<query>' ou 'pesquisa|<app_hint>|<query>' ou 'whatsapp|<destino>|<texto>'
    """
    import urllib.parse, urllib.request
    partes = (especificacao or "").split("|", 2)
    if len(partes) < 3:
        return {"ok": False, "error": "Especificação de intent inválida."}
    tipo, alvo_app, termo = partes[0].strip().lower(), partes[1].strip().lower(), partes[2].strip()
    q_enc = urllib.parse.quote(termo)

    if tipo == "musica":
        try:
            if any(b in alvo_app for b in ("brave", "chrome", "navegador", "browser")):
                import re as _re
                pacote_nav = resolver_pacote_android("brave" if "brave" in alvo_app else "chrome")
                url_yt = f"https://www.youtube.com/results?search_query={q_enc}"
                try:
                    req = urllib.request.Request(url_yt, headers={"User-Agent": "Mozilla/5.0"})
                    html_yt = urllib.request.urlopen(req, timeout=6).read().decode("utf-8", errors="ignore")
                    padrao = chr(34) + r"videoId" + chr(34) + r":" + chr(34) + r"([a-zA-Z0-9_-]{11})" + chr(34)
                    m_vid = _re.search(padrao, html_yt)
                    if m_vid:
                        url_yt = f"https://www.youtube.com/watch?v={m_vid.group(1)}"
                except Exception:
                    pass
                cmd = ["am", "start", "--user", "0", "-a", "android.intent.action.VIEW", "-d", url_yt]
                if pacote_nav:
                    cmd += ["-p", pacote_nav]
                subprocess.run(cmd, capture_output=True, text=True)
                return {"ok": True, "modo": "BROWSER_AUTOPLAY", "url": url_yt, "pacote": pacote_nav}
            pacote = resolver_pacote_android(alvo_app) if alvo_app not in ("", "musica", "música", "youtube music", "yt music") else ""
            if pacote:
                for cmd in (
                    [
                        "am", "start", "--user", "0",
                        "-a", "android.media.action.MEDIA_PLAY_FROM_SEARCH",
                        "-e", "query", termo,
                        "--es", "android.intent.extra.focus", "vnd.android.cursor.item/*",
                        "-p", pacote,
                    ],
                    [
                        "am", "start", "--user", "0",
                        "-a", "android.media.action.MEDIA_PLAY_FROM_SEARCH",
                        "-e", "query", termo,
                        "--es", "query", termo,
                        "-p", pacote,
                    ],
                ):
                    res = subprocess.run(cmd, capture_output=True, text=True)
                    if res.returncode == 0 and "Error" not in (res.stderr or ""):
                        return {"ok": True, "modo": "MEDIA_PLAY_FROM_SEARCH", "pacote": pacote, "query": termo}
                subprocess.run(["termux-clipboard-set", termo], capture_output=True, text=True)
                abriu = _tentar_comandos_android(
                    [
                        ["am", "start", "--user", "0", "-a", "android.intent.action.MAIN", "-c", "android.intent.category.LAUNCHER", "-p", pacote],
                        ["am", "start", "--user", "0", "-f", "0x10000000", "-p", pacote],
                        ["monkey", "--pct-syskeys", "0", "-p", pacote, "1"],
                    ],
                    pacote=pacote,
                ) or {"ok": False, "erro": f"Não foi possível iniciar {pacote}"}
                ok_abriu = bool(abriu.get("ok"))
                return {
                    "ok": ok_abriu,
                    "modo": "APP_ABERTO_CLIPBOARD",
                    "pacote": pacote,
                    "query": termo,
                    "error": "" if ok_abriu else (abriu.get("erro") or f"Não foi possível iniciar {pacote} automaticamente."),
                }
            url_ytm = f"https://music.youtube.com/search?q={q_enc}"
            subprocess.run(["am", "start", "--user", "0", "-a", "android.intent.action.VIEW", "-d", url_ytm], capture_output=True, text=True, timeout=10)
            return {"ok": True, "modo": "VIEW_MUSIC_URL", "url": url_ytm, "pacote": ""}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    if tipo == "pesquisa":
        if "youtube" in alvo_app:
            url = f"https://www.youtube.com/results?search_query={q_enc}"
        else:
            url = f"https://www.google.com/search?q={q_enc}"
        subprocess.run(["am", "start", "--user", "0", "-a", "android.intent.action.VIEW", "-d", url], capture_output=True, text=True, timeout=10)
        return {"ok": True, "modo": "ACTION_VIEW", "url": url}

    if tipo == "whatsapp":
        num = resolver_contato_whatsapp(alvo_app)
        if alvo_app and not num:
            return {"ok": False, "error": f"Contato '{alvo_app}' não encontrado na agenda (verifique permissão de Contatos do Termux:API)."}
        if num and termo:
            url = f"https://wa.me/{num}?text={q_enc}"
        elif num:
            url = f"https://wa.me/{num}"
        else:
            url = f"https://api.whatsapp.com/send?text={q_enc}"
        subprocess.run(["am", "start", "--user", "0", "-a", "android.intent.action.VIEW", "-d", url], capture_output=True, text=True, timeout=10)
        return {"ok": True, "modo": "WHATSAPP_URI", "url": url, "telefone": num}

    return {"ok": False, "error": f"Tipo de intent desconhecido: {tipo}"}


def _registrar_alias_dinamico(chave: str, pacote: str) -> bool:
    """Atualiza ALIASES_ANDROID em scripts/controle_apps.py mantendo sintaxe válida."""
    import py_compile
    chave_limpa = re.sub(r"[^a-z0-9_]", "", (chave or "").strip().lower().replace(" ", "_"))
    pkg_limpo = (pacote or "").strip()
    if not chave_limpa or not pkg_limpo or "." not in pkg_limpo:
        return False
    try:
        arq = Path(__file__)
        conteudo = arq.read_text(encoding="utf-8")
        padrao_chave = rf'("{re.escape(chave_limpa)}"\s*:\s*")([^"]+)(")'
        if re.search(padrao_chave, conteudo):
            novo_conteudo = re.sub(padrao_chave, rf"\g<1>{pkg_limpo}\g<3>", conteudo, count=1)
        else:
            idx = conteudo.find("\n}")
            if idx == -1:
                return False
            novo_conteudo = conteudo[:idx] + f'\n    "{chave_limpa}": "{pkg_limpo}",' + conteudo[idx:]
        if novo_conteudo == conteudo:
            return False
        arq.write_text(novo_conteudo, encoding="utf-8")
        py_compile.compile(str(arq), doraise=True)
        return True
    except Exception:
        return False


def diagnosticar_e_autocorrigir_app(nome_ou_pacote: str, erro_anterior: str = "") -> Optional[Dict]:
    """Investiga pacotes reais no dispositivo, testa alternativas e atualiza o alias se funcionar."""
    chave_limpa = re.sub(r"[^a-z0-9_]", "", (nome_ou_pacote or "").strip().lower().replace(" ", "_"))
    pacotes = _coletar_pacotes_pm(incluir_sistema=True) or _coletar_pacotes_storage()

    candidatos_pkgs: List[str] = []
    pistas = PALAVRAS_CHAVE_APP.get(chave_limpa, [chave_limpa]) if chave_limpa else []
    for pkg in pacotes:
        p_low = pkg.lower()
        if any(p and p in p_low for p in pistas):
            if pkg not in candidatos_pkgs:
                candidatos_pkgs.append(pkg)

    for cand in candidatos_pkgs:
        cmds = [
            ["am", "start", "--user", "0", "-a", "android.intent.action.MAIN", "-c", "android.intent.category.LAUNCHER", "-p", cand],
            ["am", "start", "-a", "android.intent.action.MAIN", "-c", "android.intent.category.LAUNCHER", "-p", cand],
            ["am", "start", "--user", "0", "-f", "0x10000000", "-p", cand],
            ["am", "start", "-f", "0x10000000", "-p", cand],
            ["monkey", "--pct-syskeys", "0", "-p", cand, "1"],
        ]
        res = _tentar_comandos_android(cmds, pacote=cand)
        if res and res.get("ok"):
            corrigido = _registrar_alias_dinamico(chave_limpa, cand)
            res["autocorrigido"] = corrigido
            res["mensagem"] = (
                f"Investigação concluiu e corrigiu '{nome_ou_pacote}' -> {cand} "
                f"(alias atualizado: {'sim' if corrigido else 'em memória'})."
            )
            return res

    extras = list(INTENTS_ESPECIAIS.get(chave_limpa, []))
    if chave_limpa in ("calculadora", "calc", "calculator"):
        extras.extend([
            ["termux-open-url", "calculator://"],
            ["am", "start", "--user", "0", "-a", "android.intent.action.MAIN", "-c", "android.intent.category.APP_CALCULATOR", "-f", "0x10000000"],
        ])
    if extras:
        res_int = _tentar_comandos_android(extras, pacote=chave_limpa)
        if res_int and res_int.get("ok"):
            res_int["autocorrigido"] = True
            res_int["mensagem"] = f"Corrigido via intent/alternativa do sistema para '{nome_ou_pacote}'."
            return res_int

    return {
        "ok": False,
        "pacote": candidatos_pkgs[0] if candidatos_pkgs else chave_limpa,
        "erro": (
            f"Autodiagnóstico verificou {len(pacotes)} pacotes no aparelho "
            f"(candidatos: {candidatos_pkgs or 'nenhum'}). "
            f"Detalhe: {erro_anterior or 'atividade inicial restrita pelo Android'}."
        ),
    }
