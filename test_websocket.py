import asyncio
import websockets
import json

async def test_client():
    uri = "ws://127.0.0.1:8000/ws/notificacoes"
    print(f"🔌 Conectando ao WebSocket: {uri}")
    
    try:
        async with websockets.connect(uri) as websocket:
            print("✅ Conectado! Aguardando notificações...")
            
            # Recebe histórico inicial
            response = await websocket.recv()
            data = json.loads(response)
            print(f"📜 Histórico recebido: {len(data.get('notificacoes', []))} notificações")
            
            # Mantém conectado e escuta mensagens
            while True:
                message = await websocket.recv()
                data = json.loads(message)
                print(f"\n🔔 NOTIFICAÇÃO RECEBIDA:")
                print(f"   Tipo: {data.get('tipo')}")
                print(f"   Mensagem: {data.get('mensagem')}")
                print(f"   Timestamp: {data.get('timestamp')}")
                
    except Exception as e:
        print(f"❌ Erro: {e}")

if __name__ == "__main__":
    asyncio.run(test_client())
