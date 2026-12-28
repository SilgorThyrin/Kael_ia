"""Sistema de plugins do Kael - carrega skills customizadas dinamicamente."""
import importlib
import sys
from pathlib import Path

# Garante que o diretório pai está no path (para rodar standalone)
_pai = str(Path(__file__).resolve().parent.parent)
if _pai not in sys.path:
    sys.path.insert(0, _pai)

PLUGINS_DIR = Path(__file__).resolve().parent

def listar_plugins() -> list[str]:
    """Lista todos os plugins disponíveis."""
    plugins = []
    for arquivo in PLUGINS_DIR.glob("plugin_*.py"):
        nome = arquivo.stem.replace("plugin_", "")
        plugins.append(nome)
    return plugins

def carregar_plugin(nome: str) -> dict | None:
    """Carrega um plugin e retorna seu registro."""
    try:
        modulo = importlib.import_module(f"plugins.plugin_{nome}")
        if hasattr(modulo, "REGISTRO"):
            return modulo.REGISTRO
        return None
    except Exception as e:
        print(f"⚠️ Erro ao carregar plugin {nome}: {e}")
        return None

def carregar_todos() -> dict:
    """Carrega todos os plugins, detectando conflitos de comandos."""
    plugins = {}
    dono_comando = {}
    for nome in sorted(listar_plugins()):
        registro = carregar_plugin(nome)
        if not registro:
            continue
        cmds = list(registro.get("comandos", []))
        conflit = [c for c in cmds if c in dono_comando]
        if conflit:
            print(f"⚠️ Conflito {conflit} em '{nome}' (dono: '{dono_comando[conflit[0]]}') — removendo duplicados")
            cmds = [c for c in cmds if c not in dono_comando]
            registro = dict(registro)
            registro["comandos"] = cmds
        for c in cmds:
            dono_comando[c] = nome
        plugins[nome] = registro
    return plugins

if __name__ == "__main__":
    print("Plugins disponíveis:", listar_plugins())
    print("Plugins carregados:", list(carregar_todos().keys()))
