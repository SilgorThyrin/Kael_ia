"""Detecta chaves API faltantes e sugere configuração."""
import re
from pathlib import Path
from core.secrets_vault import vault

class KeyDetector:
    """Detecta chaves API necessárias e verifica se estão configuradas."""
    
    def __init__(self):
        self.patterns = {
            "openweathermap": r"OPENWEATHER_API_KEY",
            "brave_search": r"BRAVE_API_KEY",
            "groq": r"GROQ_API_KEY",
            "gemini": r"GEMINI_API_KEY",
        }
    
    def detectar_necessidades(self) -> list:
        """Detecta quais chaves são necessárias pelos plugins."""
        necessidades = []
        
        for provedor, pattern in self.patterns.items():
            # Verifica se algum plugin usa essa chave
            valor_vault = vault.obter_secret(provedor, "api_key")
            valor_env = __import__('os').environ.get(pattern, "")
            
            if not valor_vault and not valor_env:
                necessidades.append({
                    "provedor": provedor,
                    "variavel": pattern,
                    "status": "faltando"
                })
            elif valor_vault:
                necessidades.append({
                    "provedor": provedor,
                    "variavel": pattern,
                    "status": "configurado_vault"
                })
            else:
                necessidades.append({
                    "provedor": provedor,
                    "variavel": pattern,
                    "status": "configurado_env"
                })
        
        return necessidades
    
    def gerar_relatorio(self) -> str:
        """Gera relatório de status das chaves."""
        necessidades = self.detectar_necessidades()
        
        configurados = [n for n in necessidades if "configurado" in n["status"]]
        faltando = [n for n in necessidades if n["status"] == "faltando"]
        
        texto = "🔐 **Status das Chaves API:**\n\n"
        
        if configurados:
            texto += f"✅ **Configuradas ({len(configurados)}):**\n"
            for n in configurados:
                fonte = "Vault" if "vault" in n["status"] else "ENV"
                texto += f"  • {n['provedor']} ({fonte})\n"
        
        if faltando:
            texto += f"\n⚠️ **Faltando ({len(faltando)}):**\n"
            for n in faltando:
                texto += f"  • {n['provedor']} - use `/secret adicionar {n['provedor']} api_key <valor>`\n"
        
        return texto

# Instância global
detector = KeyDetector()

if __name__ == "__main__":
    print(detector.gerar_relatorio())
