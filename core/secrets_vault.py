"""Sistema de gerenciamento de secrets com isolamento por provedor."""
import json
import os
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List

SECRETS_DIR = Path(__file__).resolve().parent.parent / "data" / "secrets"
REGISTRY_FILE = SECRETS_DIR / "secrets_registry.json"

class SecretsVault:
    """Cofre de secrets com isolamento por provedor."""
    
    def __init__(self):
        SECRETS_DIR.mkdir(parents=True, exist_ok=True)
        self._registry = self._carregar_registry()
    
    def _carregar_registry(self) -> dict:
        """Carrega registro de secrets existentes."""
        if REGISTRY_FILE.exists():
            try:
                return json.loads(REGISTRY_FILE.read_text())
            except Exception:
                pass
        return {"secrets": {}, "ultima_atualizacao": None}
    
    def _salvar_registry(self):
        """Salva registro atualizado."""
        self._registry["ultima_atualizacao"] = datetime.now().isoformat()
        REGISTRY_FILE.write_text(json.dumps(self._registry, indent=2, ensure_ascii=False))
    
    def _ofuscar(self, valor: str) -> str:
        """Ofuscação simples (não é criptografia forte, mas esconde o valor)."""
        # XOR com chave derivada do nome do arquivo
        chave = hashlib.sha256(SECRETS_DIR.name.encode()).digest()
        valor_bytes = valor.encode('utf-8')
        ofuscado = bytes([v ^ chave[i % len(chave)] for i, v in enumerate(valor_bytes)])
        return ofuscado.hex()
    
    def _desofuscar(self, valor_ofuscado: str) -> str:
        """Reverte ofuscação."""
        chave = hashlib.sha256(SECRETS_DIR.name.encode()).digest()
        valor_bytes = bytes.fromhex(valor_ofuscado)
        original = bytes([v ^ chave[i % len(chave)] for i, v in enumerate(valor_bytes)])
        return original.decode('utf-8')
    
    def salvar_secret(self, provedor: str, chave: str, valor: str, metadata: dict = None) -> bool:
        """Salva um secret isolado por provedor."""
        # Validações
        if not provedor or not chave or not valor:
            return False
        
        # Normaliza nome do provedor
        provedor = provedor.lower().strip().replace(" ", "_")
        
        # Caminho do arquivo isolado
        arquivo_secret = SECRETS_DIR / f"{provedor}.json"
        
        # Carrega ou cria estrutura do provedor
        dados_provedor = {}
        if arquivo_secret.exists():
            try:
                dados_provedor = json.loads(arquivo_secret.read_text())
            except Exception:
                pass
        
        # Salva valor ofuscado
        dados_provedor[chave] = {
            "valor": self._ofuscar(valor),
            "criado_em": datetime.now().isoformat(),
            "metadata": metadata or {}
        }
        
        # Escreve arquivo isolado
        arquivo_secret.write_text(json.dumps(dados_provedor, indent=2, ensure_ascii=False))
        
        # Atualiza registry
        self._registry["secrets"][provedor] = {
            "arquivo": f"{provedor}.json",
            "chaves": list(dados_provedor.keys()),
            "ultima_atualizacao": datetime.now().isoformat()
        }
        self._salvar_registry()
        
        return True
    
    def obter_secret(self, provedor: str, chave: str) -> Optional[str]:
        """Obtém um secret específico."""
        provedor = provedor.lower().strip().replace(" ", "_")
        arquivo_secret = SECRETS_DIR / f"{provedor}.json"
        
        if not arquivo_secret.exists():
            return None
        
        try:
            dados = json.loads(arquivo_secret.read_text())
            if chave in dados:
                return self._desofuscar(dados[chave]["valor"])
        except Exception:
            pass
        
        return None
    
    def listar_secrets(self, provedor: str = None) -> dict:
        """Lista secrets (sem expor valores)."""
        if provedor:
            provedor = provedor.lower().strip().replace(" ", "_")
            if provedor in self._registry["secrets"]:
                info = self._registry["secrets"][provedor]
                return {
                    "provedor": provedor,
                    "chaves": info["chaves"],
                    "ultima_atualizacao": info["ultima_atualizacao"]
                }
            return {"erro": f"Provedor '{provedor}' não encontrado"}
        else:
            return {
                "total_provedores": len(self._registry["secrets"]),
                "provedores": {
                    p: {
                        "chaves": info["chaves"],
                        "ultima_atualizacao": info["ultima_atualizacao"]
                    }
                    for p, info in self._registry["secrets"].items()
                }
            }
    
    def remover_secret(self, provedor: str, chave: str = None) -> bool:
        """Remove secret específico ou todo o provedor."""
        provedor = provedor.lower().strip().replace(" ", "_")
        arquivo_secret = SECRETS_DIR / f"{provedor}.json"
        
        if not arquivo_secret.exists():
            return False
        
        if chave:
            # Remove apenas uma chave
            try:
                dados = json.loads(arquivo_secret.read_text())
                if chave in dados:
                    del dados[chave]
                    arquivo_secret.write_text(json.dumps(dados, indent=2))
                    
                    # Atualiza registry
                    if provedor in self._registry["secrets"]:
                        self._registry["secrets"][provedor]["chaves"] = list(dados.keys())
                        if not dados:
                            del self._registry["secrets"][provedor]
                    self._salvar_registry()
                    return True
            except Exception:
                pass
        else:
            # Remove todo o provedor
            arquivo_secret.unlink()
            if provedor in self._registry["secrets"]:
                del self._registry["secrets"][provedor]
                self._salvar_registry()
            return True
        
        return False
    
    def verificar_dependencias(self) -> dict:
        """Verifica quais secrets estão faltando para os plugins."""
        dependencias = {
            "openweathermap": {"chave": "api_key", "plugin": "plugin_clima_real.py"},
            "brave_search": {"chave": "api_key", "plugin": "plugin_pesquisa_brave.py"},
            "groq": {"chave": "api_key", "plugin": "api_caller.py"},
            "gemini": {"chave": "api_key", "plugin": "api_caller.py"},
        }
        
        faltando = []
        configurados = []
        
        for provedor, info in dependencias.items():
            valor = self.obter_secret(provedor, info["chave"])
            if valor:
                configurados.append({"provedor": provedor, "plugin": info["plugin"]})
            else:
                faltando.append({"provedor": provedor, "chave": info["chave"], "plugin": info["plugin"]})
        
        return {
            "configurados": configurados,
            "faltando": faltando
        }

# Instância global
vault = SecretsVault()

if __name__ == "__main__":
    # Teste
    print("=== Salvando secrets ===")
    vault.salvar_secret("teste_api", "api_key", "chave_super_secreta_123", {"ambiente": "teste"})
    vault.salvar_secret("teste_api", "secret", "outro_valor_secreto")
    
    print("\n=== Lendo secret ===")
    valor = vault.obter_secret("teste_api", "api_key")
    print(f"Valor recuperado: {valor}")
    
    print("\n=== Listando secrets ===")
    print(vault.listar_secrets())
    
    print("\n=== Verificando dependências ===")
    print(vault.verificar_dependencias())
