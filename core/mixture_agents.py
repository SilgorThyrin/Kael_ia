"""
Mixture of Agents: consulta múltiplos LLMs e agrega as melhores respostas.
"""
import json
import requests
from typing import List, Dict, Optional
from datetime import datetime

class MixtureOfAgents:
    def __init__(self):
        self.apis = {
            "groq": {
                "url": "https://api.groq.com/openai/v1/chat/completions",
                "models": ["qwen/qwen3.8-27b", "llama-3.3-70b-versatile"]
            },
            "gemini": {
                "url": "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                "models": ["gemini-1.5-flash", "gemini-1.5-pro"]
            },
            "nvidia": {
                "url": "https://integrate.api.nvidia.com/v1/chat/completions",
                "models": ["mistralai/mistral-large-4-1t-a52b"]
            }
        }
        
    def consultar_todos(self, pergunta: str, contexto: Optional[str] = None) -> Dict:
        """Consulta todos os LLMs disponíveis e retorna respostas agregadas."""
        respostas = []
        erros = []
        
        # Groq
        try:
            resp = self._consultar_groq(pergunta, contexto)
            if resp:
                respostas.append({"fonte": "groq", "resposta": resp})
        except Exception as e:
            erros.append(f"Groq: {str(e)}")
        
        # Gemini
        try:
            resp = self._consultar_gemini(pergunta, contexto)
            if resp:
                respostas.append({"fonte": "gemini", "resposta": resp})
        except Exception as e:
            erros.append(f"Gemini: {str(e)}")
        
        # NVIDIA
        try:
            resp = self._consultar_nvidia(pergunta, contexto)
            if resp:
                respostas.append({"fonte": "nvidia", "resposta": resp})
        except Exception as e:
            erros.append(f"NVIDIA: {str(e)}")
        
        # Agregar melhor resposta
        melhor = self._selecionar_melhor(respostas) if respostas else None
        
        return {
            "sucesso": len(respostas) > 0,
            "respostas": respostas,
            "melhor": melhor,
            "erros": erros,
            "total_consultas": len(respostas)
        }
    
    def _consultar_groq(self, pergunta: str, contexto: Optional[str]) -> Optional[str]:
        """Consulta API Groq."""
        try:
            headers = {
                "Authorization": f"Bearer {self._get_api_key('groq')}",
                "Content-Type": "application/json"
            }
            
            messages = []
            if contexto:
                messages.append({"role": "system", "content": contexto})
            messages.append({"role": "user", "content": pergunta})
            
            data = {
                "model": "qwen/qwen3.8-27b",
                "messages": messages,
                "temperature": 0.7,
                "max_tokens": 1000
            }
            
            response = requests.post(
                self.apis["groq"]["url"],
                headers=headers,
                json=data,
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()["choices"][0]["message"]["content"]
        except:
            pass
        return None
    
    def _consultar_gemini(self, pergunta: str, contexto: Optional[str]) -> Optional[str]:
        """Consulta API Gemini."""
        try:
            api_key = self._get_api_key('gemini')
            model = "gemini-1.5-flash"
            
            url = self.apis["gemini"]["url"].format(model=model)
            
            contents = []
            if contexto:
                contents.append({"role": "user", "parts": [{"text": contexto}]})
            contents.append({"role": "user", "parts": [{"text": pergunta}]})
            
            data = {"contents": contents}
            
            response = requests.post(
                f"{url}?key={api_key}",
                json=data,
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()["candidates"][0]["content"]["parts"][0]["text"]
        except:
            pass
        return None
    
    def _consultar_nvidia(self, pergunta: str, contexto: Optional[str]) -> Optional[str]:
        """Consulta API NVIDIA."""
        try:
            headers = {
                "Authorization": f"Bearer {self._get_api_key('nvidia')}",
                "Content-Type": "application/json"
            }
            
            messages = []
            if contexto:
                messages.append({"role": "system", "content": contexto})
            messages.append({"role": "user", "content": pergunta})
            
            data = {
                "model": "mistralai/mistral-large-4-1t-a52b",
                "messages": messages,
                "temperature": 0.7,
                "max_tokens": 1000
            }
            
            response = requests.post(
                self.apis["nvidia"]["url"],
                headers=headers,
                json=data,
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()["choices"][0]["message"]["content"]
        except:
            pass
        return None
    
    def _selecionar_melhor(self, respostas: List[Dict]) -> Dict:
        """Seleciona a melhor resposta baseada em critérios."""
        if not respostas:
            return None
        
        # Critérios simples: tamanho e presença de palavras-chave
        melhor = max(respostas, key=lambda r: len(r["resposta"]))
        return melhor
    
    def _get_api_key(self, servico: str) -> str:
        """Obtém chave da API do cofre seguro."""
        try:
            with open("config_apis.json", "r") as f:
                config = json.load(f)
                return config.get(servico, {}).get("api_key", "")
        except:
            return ""

# Instância global
mixture = MixtureOfAgents()
