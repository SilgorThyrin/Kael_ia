"""Rastreador de métricas da API: requisições, latência, erros e custos."""
import json
from pathlib import Path
from collections import defaultdict
from datetime import datetime

DB_PATH = Path("data/metricas_api.json")

class MetricasAPI:
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.dados = self._carregar()
    
    def _carregar(self) -> dict:
        if self.db_path.exists():
            try:
                return json.loads(self.db_path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {
            "total_requisicoes": 0,
            "total_erros": 0,
            "provedores": {},
            "historico_recente": []
        }
    
    def _salvar(self):
        self.db_path.write_text(json.dumps(self.dados, indent=2, ensure_ascii=False), encoding="utf-8")
    
    def registrar(self, provedor: str, sucesso: bool, latencia: float, tokens_estimados: int = 0):
        self.dados["total_requisicoes"] += 1
        if not sucesso:
            self.dados["total_erros"] += 1
        
        if provedor not in self.dados["provedores"]:
            self.dados["provedores"][provedor] = {"requisicoes": 0, "erros": 0, "latencia_total": 0.0}
        
        self.dados["provedores"][provedor]["requisicoes"] += 1
        if not sucesso:
            self.dados["provedores"][provedor]["erros"] += 1
        self.dados["provedores"][provedor]["latencia_total"] += latencia
        
        self.dados["historico_recente"].append({
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "provedor": provedor,
            "sucesso": sucesso,
            "latencia": round(latencia, 3),
            "tokens": tokens_estimados
        })
        if len(self.dados["historico_recente"]) > 100:
            self.dados["historico_recente"] = self.dados["historico_recente"][-100:]
        
        self._salvar()
    
    def resumo(self) -> dict:
        resumo_provedores = {}
        for prov, dados in self.dados["provedores"].items():
            req = dados["requisicoes"]
            resumo_provedores[prov] = {
                "requisicoes": req,
                "erros": dados["erros"],
                "latencia_media": round(dados["latencia_total"] / req, 3) if req > 0 else 0.0,
                "taxa_sucesso": round(((req - dados["erros"]) / req) * 100, 1) if req > 0 else 0.0
            }
        
        total = self.dados["total_requisicoes"]
        erros = self.dados["total_erros"]
        return {
            "total_requisicoes": total,
            "total_erros": erros,
            "taxa_sucesso_geral": round(((total - erros) / total) * 100, 1) if total > 0 else 0.0,
            "provedores": resumo_provedores,
            "historico_recente": self.dados["historico_recente"][-20:]
        }
    
    def limpar(self):
        self.dados = {"total_requisicoes": 0, "total_erros": 0, "provedores": {}, "historico_recente": []}
        self._salvar()

_metricas = None
def get_metricas() -> MetricasAPI:
    global _metricas
    if _metricas is None:
        _metricas = MetricasAPI()
    return _metricas
