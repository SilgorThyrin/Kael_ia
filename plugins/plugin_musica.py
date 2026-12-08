"""Plugin de controle de música via termux-media-player."""
import subprocess
import json

REGISTRO = {
    "nome": "Música",
    "versao": "1.0",
    "descricao": "Controle do player de mídia do Android",
    "comandos": ["/musica", "/play", "/player"],
    "autor": "Kael"
}

def _executar_comando(acao: str) -> dict:
    """Executa comando termux-media-player."""
    try:
        r = subprocess.run(
            ["termux-media-player", acao],
            capture_output=True, text=True, timeout=5
        )
        return {"sucesso": r.returncode == 0, "saida": r.stdout.strip(), "erro": r.stderr.strip()}
    except FileNotFoundError:
        return {"sucesso": False, "erro": "termux-media-player não instalado. Instale: pkg install termux-api"}
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}

def _info() -> dict:
    """Obtém info do player."""
    try:
        r = subprocess.run(
            ["termux-media-player", "info"],
            capture_output=True, text=True, timeout=5
        )
        if r.returncode == 0 and r.stdout.strip():
            return json.loads(r.stdout)
        return {}
    except Exception:
        return {}

def handler(comando: str, args: list) -> str:
    if not args:
        info = _info()
        if info:
            return (f"🎵 **Player:**\n"
                    f"🎶 Título: {info.get('title', 'N/A')}\n"
                    f"👤 Artista: {info.get('artist', 'N/A')}\n"
                    f"💿 Álbum: {info.get('album', 'N/A')}\n"
                    f"⏱️ Duração: {info.get('duration', 'N/A')}ms")
        return "⚠️ Nenhum player ativo.\nComandos: /play <arquivo>, /pause, /resume, /stop, /next, /prev"
    
    acao = args[0].lower()
    
    if acao in ["play", "tocar"]:
        if len(args) < 2:
            return "⚠️ Uso: /play <caminho_do_arquivo>"
        arquivo = " ".join(args[1:])
        resultado = _executar_comando(f"play {arquivo}")
        if resultado["sucesso"]:
            return f"▶️ **Reproduzindo:** {arquivo}"
        return f"❌ Erro: {resultado['erro']}"
    
    acoes_map = {
        "pause": "⏸️ Pausado",
        "resume": "▶️ Retomado",
        "stop": "⏹️ Parado",
        "next": "⏭️ Próxima faixa",
        "prev": "⏮️ Faixa anterior",
    }
    
    if acao in acoes_map:
        resultado = _executar_comando(acao)
        if resultado["sucesso"]:
            return acoes_map[acao]
        return f"❌ Erro: {resultado['erro']}"
    
    return f"⚠️ Ação desconhecida: {acao}\nUse: play, pause, resume, stop, next, prev"

if __name__ == "__main__":
    print(handler("/musica", []))
