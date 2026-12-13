"""
APIs públicas integradas para o Kael.
"""
import requests
import json
from typing import Dict, List, Optional

class PublicAPIs:
    def __init__(self):
        self.apis = {
            "clima": {
                "openweathermap": "https://api.openweathermap.org/data/2.5/weather",
                "weatherapi": "https://api.weatherapi.com/v1/current.json"
            },
            "financas": {
                "alpha_vantage": "https://www.alphavantage.co/query",
                "yahoo": "https://query1.finance.yahoo.com/v8/finance/chart"
            },
            "jogos": {
                "rawg": "https://api.rawg.io/api/games",
                "igdb": "https://api.igdb.com/v4/games"
            },
            "stackoverflow": "https://api.stackexchange.com/2.3/questions"
        }
    
    def buscar_clima(self, cidade: str) -> Dict:
        """Busca clima atual de uma cidade."""
        try:
            # OpenWeatherMap (precisa de API key)
            api_key = self._get_api_key("openweathermap")
            if api_key:
                response = requests.get(
                    f"{self.apis['clima']['openweathermap']}?q={cidade}&appid={api_key}&units=metric&lang=pt_br",
                    timeout=10
                )
                if response.status_code == 200:
                    data = response.json()
                    return {
                        "sucesso": True,
                        "cidade": data["name"],
                        "temperatura": data["main"]["temp"],
                        "descricao": data["weather"][0]["description"],
                        "umidade": data["main"]["humidity"],
                        "vento": data["wind"]["speed"]
                    }
        except:
            pass
        return {"sucesso": False, "erro": "Não foi possível obter clima"}
    
    def buscar_acao(self, simbolo: str) -> Dict:
        """Busca preço atual de uma ação."""
        try:
            # Yahoo Finance (não precisa de API key)
            response = requests.get(
                f"{self.apis['financas']['yahoo']}/{simbolo}",
                params={"interval": "1d", "range": "1d"},
                timeout=10
            )
            if response.status_code == 200:
                data = response.json()
                if "chart" in data and "result" in data["chart"]:
                    result = data["chart"]["result"][0]
                    meta = result["meta"]
                    return {
                        "sucesso": True,
                        "simbolo": meta["symbol"],
                        "preco": meta["regularMarketPrice"],
                        "moeda": meta["currency"],
                        "variacao": meta.get("regularMarketChange", 0)
                    }
        except:
            pass
        return {"sucesso": False, "erro": "Não foi possível obter dados da ação"}
    
    def buscar_jogo(self, nome: str) -> Dict:
        """Busca informações de um jogo."""
        try:
            # RAWG.io (precisa de API key)
            api_key = self._get_api_key("rawg")
            if api_key:
                response = requests.get(
                    f"{self.apis['jogos']['rawg']}?search={nome}&key={api_key}",
                    timeout=10
                )
                if response.status_code == 200:
                    data = response.json()
                    if "results" in data and len(data["results"]) > 0:
                        jogo = data["results"][0]
                        return {
                            "sucesso": True,
                            "nome": jogo["name"],
                            "plataformas": [p["platform"]["name"] for p in jogo["platforms"]],
                            "generos": [g["name"] for g in jogo["genres"]],
                            "nota": jogo.get("metacritic", "N/A"),
                            "data_lancamento": jogo["released"]
                        }
        except:
            pass
        return {"sucesso": False, "erro": "Não foi possível obter dados do jogo"}
    
    def buscar_stackoverflow(self, erro: str, linguagem: str = "python") -> Dict:
        """Busca soluções no Stack Overflow."""
        try:
            response = requests.get(
                self.apis["stackoverflow"],
                params={
                    "order": "desc",
                    "sort": "relevance",
                    "q": f"{erro} [{linguagem}]",
                    "site": "stackoverflow",
                    "pagesize": 5
                },
                timeout=10
            )
            if response.status_code == 200:
                data = response.json()
                if "items" in data:
                    resultados = []
                    for item in data["items"][:3]:
                        resultados.append({
                            "titulo": item["title"],
                            "link": item["link"],
                            "respostas": item["answer_count"],
                            "score": item["score"]
                        })
                    return {
                        "sucesso": True,
                        "resultados": resultados
                    }
        except:
            pass
        return {"sucesso": False, "erro": "Não foi possível buscar no Stack Overflow"}
    
    def _get_api_key(self, servico: str) -> str:
        """Obtém chave da API do cofre seguro."""
        try:
            with open("config_apis.json", "r") as f:
                config = json.load(f)
                return config.get(servico, {}).get("api_key", "")
        except:
            return ""

# Instância global
apis = PublicAPIs()
