"""Plugin de gerenciamento de arquivos."""
import os
import shutil
from pathlib import Path

REGISTRO = {
    "nome": "Arquivos",
    "versao": "2.0",
    "descricao": "Gerenciamento de arquivos e diretórios",
    "comandos": ["/arquivo", "/arquivos", "/file", "/files"],
    "autor": "Kael"
}
METADATA = REGISTRO

HOME = Path.home()
PROTEGIDOS = {HOME.resolve(), (HOME / "Kael_ia").resolve()}

def handler(comando: str, args: list) -> str:
    if not args:
        return "❌ Uso: /arquivos <listar|criar|info|apagar|mover|copiar> [args]"
    acao = args[0].lower()

    if acao == "listar":
        caminho = Path(args[1] if len(args) > 1 else ".").expanduser()
        try:
            items = sorted(caminho.iterdir(), key=lambda p: p.name)
            out = [f"📁 Conteúdo de {caminho}:"]
            for it in items[:20]:
                out.append(f"  {'📁' if it.is_dir() else '📄'} {it.name}")
            if len(items) > 20:
                out.append(f"  ... e mais {len(items)-20} itens")
            return "\n".join(out)
        except Exception as e:
            return f"❌ Erro: {e}"

    if acao == "criar":
        if len(args) < 2:
            return "❌ Uso: /arquivos criar <caminho>"
        p = Path(args[1]).expanduser()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.touch()
        return f"✅ Arquivo criado: {p}"

    if acao == "info":
        if len(args) < 2:
            return "❌ Uso: /arquivos info <caminho>"
        p = Path(args[1]).expanduser()
        st = p.stat()
        return (f"📊 **{p.name}**\n  Tamanho: {st.st_size} bytes ({st.st_size/1024:.2f} KB)\n"
                f"  Tipo: {'Diretório' if p.is_dir() else 'Arquivo'}")

    if acao == "apagar":
        if len(args) < 2:
            return "❌ Uso: /arquivos apagar <caminho>"
        p = Path(args[1]).expanduser().resolve()
        if p in PROTEGIDOS or p == Path("/"):
            return "🛡️ Bloqueado: caminho protegido"
        if p.is_dir():
            shutil.rmtree(p)
            return f"✅ Diretório removido: {p}"
        p.unlink()
        return f"✅ Arquivo removido: {p}"

    if acao in ("mover", "copiar"):
        if len(args) < 3:
            return f"❌ Uso: /arquivos {acao} <origem> <destino>"
        ori = Path(args[1]).expanduser()
        dst = Path(args[2]).expanduser()
        dst.parent.mkdir(parents=True, exist_ok=True)
        if acao == "mover":
            shutil.move(str(ori), str(dst))
            return f"✅ Movido: {ori} → {dst}"
        if ori.is_dir():
            shutil.copytree(ori, dst, dirs_exist_ok=True)
        else:
            shutil.copy2(ori, dst)
        return f"✅ Copiado: {ori} → {dst}"

    return f"❌ Ação desconhecida: {acao}"
