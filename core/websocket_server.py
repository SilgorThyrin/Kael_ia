"""Servidor WebSocket para comunicação multi-dispositivo (Mobile ↔ PC)."""
import json
import asyncio
from pathlib import Path
from datetime import datetime

try:
    import websockets
    HAS_WEBSOCKETS = True
except ImportError:
    HAS_WEBSOCKETS = False

WS_PORT = 8765
LOG_FILE = Path(__file__).resolve().parent.parent / "data" / "websocket_log.jsonl"

clientes_conectados = set()

async def handler(websocket):
    """Handler de conexão WebSocket."""
    clientes_conectados.add(websocket)
    addr = websocket.remote_address
    print(f"🟢 Cliente conectado: {addr}")
    
    try:
        async for message in websocket:
            try:
                dados = json.loads(message)
                tipo = dados.get("tipo", "mensagem")
                conteudo = dados.get("conteudo", "")
                
                # Log
                log_entry = {
                    "timestamp": datetime.now().isoformat(),
                    "origem": str(addr),
                    "tipo": tipo,
                    "conteudo": conteudo[:200]
                }
                _salvar_log(log_entry)
                
                # Resposta de eco (placeholder - integrar com Kael depois)
                resposta = {
                    "tipo": "resposta",
                    "conteudo": f"Recebido: {conteudo[:100]}",
                    "timestamp": datetime.now().isoformat()
                }
                await websocket.send(json.dumps(resposta))
                
                # Broadcast para outros clientes
                for cliente in clientes_conectados:
                    if cliente != websocket:
                        try:
                            await cliente.send(json.dumps({
                                "tipo": "broadcast",
                                "origem": str(addr),
                                "conteudo": conteudo
                            }))
                        except Exception:
                            pass
            except json.JSONDecodeError:
                await websocket.send(json.dumps({"erro": "JSON inválido"}))
    except Exception as e:
        print(f"⚠️ Erro com {addr}: {e}")
    finally:
        clientes_conectados.remove(websocket)
        print(f"🔴 Cliente desconectado: {addr}")

def _salvar_log(entry: dict):
    try:
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(LOG_FILE, "a") as f:
            f.write(json.dumps(entry) + "\n")
    except Exception:
        pass

async def main():
    if not HAS_WEBSOCKETS:
        print("❌ websockets não instalado. Rode: pip install websockets")
        return
    
    print(f"🌐 WebSocket server em ws://0.0.0.0:{WS_PORT}")
    async with websockets.serve(handler, "0.0.0.0", WS_PORT):
        await asyncio.Future()  # roda para sempre

if __name__ == "__main__":
    print("=== WebSocket Server ===")
    print(f"websockets instalado: {HAS_WEBSOCKETS}")
    print(f"Porta: {WS_PORT}")
    print(f"Log: {LOG_FILE}")
    if HAS_WEBSOCKETS:
        print("\n🚀 Iniciando servidor...")
        asyncio.run(main())
    else:
        print("\n❌ Instale websockets: pip install websockets")
