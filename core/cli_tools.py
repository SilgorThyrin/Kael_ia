"""Wrapper seguro do cli-hub (CLI-Anything). subprocess sem shell, allowlist."""
import shutil, subprocess

COMANDOS = {"list", "search", "info", "install", "update", "uninstall", "launch"}

def cli_hub(acao, *args, timeout=120):
    if acao not in COMANDOS:
        return {"sucesso": False, "erro": f"acao nao permitida: {acao}"}
    exe = shutil.which("cli-hub")
    if not exe:
        return {"sucesso": False, "erro": "cli-hub nao instalado (pip install cli-anything-hub)"}
    try:
        p = subprocess.run([exe, acao, *args], capture_output=True, text=True, timeout=timeout)
        saida = (p.stdout or "") + (p.stderr or "")
        return {"sucesso": p.returncode == 0, "saida": saida.strip(), "codigo": p.returncode}
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}
