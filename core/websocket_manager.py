from fastapi import WebSocket, WebSocketDisconnect
import asyncio
import json
from typing import List
from datetime import datetime

class WebSocketManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.notification_history: List[dict] = []  # Últimas 50 notificações
        
    async def connect(self, websocket: WebSocket):
        """Aceita nova conexão WebSocket."""
        await websocket.accept()
        self.active_connections.append(websocket)
        print(f"📡 Cliente conectado. Total: {len(self.active_connections)}")
        
        # Envia histórico recente para o novo cliente
        await websocket.send_text(json.dumps({
            "tipo": "historico",
            "notificacoes": self.notification_history[-10:]  # Últimas 10
        }))
    
    def disconnect(self, websocket: WebSocket):
        """Remove conexão fechada."""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        print(f"📡 Cliente desconectado. Total: {len(self.active_connections)}")
    
    async def broadcast(self, mensagem: str, tipo: str = "tarefa_concluida"):
        """Envia mensagem para TODOS os clientes conectados."""
        if not self.active_connections:
            print("⚠️ Nenhum cliente conectado. Notificação salva no histórico.")
        
        notificacao = {
            "tipo": tipo,
            "mensagem": mensagem,
            "timestamp": datetime.now().isoformat()
        }
        
        # Salva no histórico (mantém últimas 50)
        self.notification_history.append(notificacao)
        if len(self.notification_history) > 50:
            self.notification_history.pop(0)
        
        # Envia para todos os clientes
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(json.dumps(notificacao))
            except Exception as e:
                print(f"❌ Erro ao enviar para cliente: {e}")
                disconnected.append(connection)
        
        # Remove clientes com erro
        for conn in disconnected:
            self.disconnect(conn)
        
        print(f"✅ Notificação enviada para {len(self.active_connections)} cliente(s)")
    
    async def send_to_user(self, user_id: str, mensagem: str, tipo: str = "mensagem"):
        """Envia mensagem para um usuário específico (futuro: autenticação)."""
        # Por enquanto, envia para todos (podemos adicionar autenticação depois)
        await self.broadcast(mensagem, tipo)

# Instância global
ws_manager = WebSocketManager()
