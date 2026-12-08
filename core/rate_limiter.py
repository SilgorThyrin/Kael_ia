"""Rate limiter simples para a API do Kael."""
import time
from collections import defaultdict
from threading import Lock

class RateLimiter:
    def __init__(self, max_requests: int = 60, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests = defaultdict(list)
        self.lock = Lock()
    
    def is_allowed(self, client_id: str = "default") -> tuple[bool, dict]:
        """Verifica se a requisição é permitida."""
        with self.lock:
            agora = time.time()
            # Remove requisições antigas
            self.requests[client_id] = [
                t for t in self.requests[client_id]
                if agora - t < self.window_seconds
            ]
            
            if len(self.requests[client_id]) >= self.max_requests:
                return False, {
                    "erro": "Rate limit excedido",
                    "limite": self.max_requests,
                    "janela": f"{self.window_seconds}s",
                    "tente_em": int(self.window_seconds - (agora - self.requests[client_id][0]))
                }
            
            self.requests[client_id].append(agora)
            return True, {
                "requests_usados": len(self.requests[client_id]),
                "limite": self.max_requests
            }
    
    def reset(self, client_id: str = "default"):
        """Reseta contador de requisições."""
        with self.lock:
            self.requests[client_id] = []

# Instância global
limiter = RateLimiter(max_requests=60, window_seconds=60)

if __name__ == "__main__":
    for i in range(5):
        allowed, info = limiter.is_allowed("teste")
        print(f"Req {i+1}: {'✅' if allowed else '❌'} {info}")
