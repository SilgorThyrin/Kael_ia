"""Memórias de Aprendizado - cache de soluções bem-sucedidas (nota >= 8)."""
import json
import os
import hashlib
from datetime import datetime
from typing import List, Dict, Optional
from core.memoria_vetorial import _tokenizar, _similaridade_cosseno


def _tf_vetor(tokens):
    v = {}
    for tok in tokens:
        v[tok] = v.get(tok, 0) + 1
    return v


def similaridade_texto(a, b):
    ta, tb = _tokenizar(a), _tokenizar(b)
    if not ta or not tb:
        return 0.0
    return _similaridade_cosseno(_tf_vetor(ta), _tf_vetor(tb))

CACHE_FILE = "data/memorias_aprendizado.json"


class MemoriaAprendizado:
    """Gerencia cache de soluções de código bem-sucedidas."""
    
    def __init__(self):
        self.memorias = self._carregar()
    
    def _carregar(self) -> List[Dict]:
        """Carrega memórias do cache."""
        if not os.path.exists(CACHE_FILE):
            return []
        try:
            with open(CACHE_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return []
    
    def _salvar(self):
        """Persiste memórias no cache."""
        os.makedirs(os.path.dirname(CACHE_FILE), exist_ok=True)
        with open(CACHE_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.memorias, f, ensure_ascii=False, indent=2)
    
    def _hash_codigo(self, codigo: str) -> str:
        """Gera hash MD5 do código para detecção de duplicatas."""
        return hashlib.md5(codigo.encode('utf-8')).hexdigest()
    
    def salvar(self, objetivo: str, codigo: str, nota: float, linguagem: str = "python", 
               contexto: str = "", threshold_nota: float = 8.0) -> bool:
        """
        Salva solução no cache se nota >= threshold.
        
        Returns:
            True se salvou, False se nota baixa ou duplicata
        """
        if nota < threshold_nota:
            return False
        
        codigo_hash = self._hash_codigo(codigo)
        
        # Verificar duplicata
        for mem in self.memorias:
            if mem['codigo_hash'] == codigo_hash:
                return False
        
        memoria = {
            'objetivo': objetivo,
            'codigo': codigo,
            'nota': nota,
            'linguagem': linguagem,
            'contexto': contexto,
            'codigo_hash': codigo_hash,
            'timestamp': datetime.now().isoformat(),
            'usos': 0
        }
        
        self.memorias.append(memoria)
        self._salvar()
        return True
    
    def buscar(self, query: str, top_k: int = 3, threshold_similaridade: float = 0.3) -> List[Dict]:
        """
        Busca soluções similares à query.
        
        Returns:
            Lista de memórias similares ordenadas por similaridade
        """
        if not self.memorias:
            return []
        
        resultados = []
        
        for mem in self.memorias:
            # Calcular similaridade entre query e objetivo
            similaridade = similaridade_texto(query, mem['objetivo'])
            
            if similaridade >= threshold_similaridade:
                resultados.append({
                    **mem,
                    'similaridade': similaridade
                })
        
        # Ordenar por similaridade (decrescente)
        resultados.sort(key=lambda x: x['similaridade'], reverse=True)
        
        return resultados[:top_k]
    
    def listar(self) -> List[Dict]:
        """Retorna todas as memórias."""
        return self.memorias
    
    def deletar(self, codigo_hash: str) -> bool:
        """Remove memória pelo hash do código."""
        tamanho_inicial = len(self.memorias)
        self.memorias = [m for m in self.memorias if m['codigo_hash'] != codigo_hash]
        
        if len(self.memorias) < tamanho_inicial:
            self._salvar()
            return True
        
        return False
    
    def incrementar_uso(self, codigo_hash: str):
        """Incrementa contador de uso da memória."""
        for mem in self.memorias:
            if mem['codigo_hash'] == codigo_hash:
                mem['usos'] = mem.get('usos', 0) + 1
                self._salvar()
                break
    
    def estatisticas(self) -> Dict:
        """Retorna estatísticas do cache."""
        total = len(self.memorias)
        if total == 0:
            return {'total': 0, 'media_nota': 0, 'media_usos': 0}
        
        media_nota = sum(m['nota'] for m in self.memorias) / total
        media_usos = sum(m.get('usos', 0) for m in self.memorias) / total
        
        return {
            'total': total,
            'media_nota': round(media_nota, 2),
            'media_usos': round(media_usos, 2)
        }


# Instância global
_memoria_instance = None


def get_memoria_aprendizado() -> MemoriaAprendizado:
    """Retorna instância global do gerenciador de memórias."""
    global _memoria_instance
    if _memoria_instance is None:
        _memoria_instance = MemoriaAprendizado()
    return _memoria_instance
