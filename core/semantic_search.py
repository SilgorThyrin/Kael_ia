"""Busca semântica local usando embeddings leves (TF-IDF como fallback)."""
import json
import math
from pathlib import Path
from collections import Counter
from typing import List, Tuple

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
EMBEDDINGS_FILE = DATA_DIR / "embeddings.json"

class SimpleEmbedder:
    """Embedder simples baseado em TF-IDF (sem dependências externas)."""
    
    def __init__(self):
        self.documents = []
        self.vocabulary = {}
        self.idf = {}
    
    def _tokenize(self, text: str) -> List[str]:
        """Tokeniza texto em palavras."""
        return text.lower().split()
    
    def fit(self, documents: List[str]):
        """Aprende vocabulário e IDF dos documentos."""
        self.documents = documents
        self.vocabulary = {}
        doc_freq = Counter()
        
        # Coleta vocabulário
        for doc in documents:
            tokens = set(self._tokenize(doc))
            for token in tokens:
                self.vocabulary[token] = len(self.vocabulary)
                doc_freq[token] += 1
        
        # Calcula IDF
        n_docs = len(documents)
        for token, freq in doc_freq.items():
            self.idf[token] = math.log((1 + n_docs) / (1 + freq)) + 1
    
    def transform(self, text: str) -> List[float]:
        """Transforma texto em vetor TF-IDF."""
        tokens = self._tokenize(text)
        tf = Counter(tokens)
        
        vocab_size = len(self.vocabulary)
        if vocab_size == 0:
            return []
        
        vector = [0.0] * vocab_size
        for token, count in tf.items():
            if token in self.vocabulary:
                idx = self.vocabulary[token]
                if 0 <= idx < vocab_size:  # Valida índice
                    tf_weight = count / max(len(tokens), 1)
                    vector[idx] = tf_weight * self.idf.get(token, 1.0)
        
        # Normaliza
        norm = math.sqrt(sum(v * v for v in vector))
        if norm > 0:
            vector = [v / norm for v in vector]
        
        return vector
    
    def similarity(self, text1: str, text2: str) -> float:
        """Calcula similaridade cosseno entre dois textos."""
        vec1 = self.transform(text1)
        vec2 = self.transform(text2)
        return sum(a * b for a, b in zip(vec1, vec2))

class SemanticSearch:
    """Sistema de busca semântica com persistência."""
    
    def __init__(self):
        self.embedder = SimpleEmbedder()
        self.documents = []
        self.metadata = []
        self._carregar()
    
    def _carregar(self):
        """Carrega documentos e embeddings do disco."""
        if EMBEDDINGS_FILE.exists():
            try:
                data = json.loads(EMBEDDINGS_FILE.read_text())
                self.documents = data.get("documents", [])
                self.metadata = data.get("metadata", [])
                if self.documents:
                    self.embedder.fit(self.documents)
            except Exception:
                pass
    
    def _salvar(self):
        """Salva documentos e embeddings no disco."""
        EMBEDDINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "documents": self.documents,
            "metadata": self.metadata
        }
        EMBEDDINGS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    
    def add_document(self, text: str, metadata: dict = None):
        """Adiciona documento ao índice."""
        self.documents.append(text)
        self.metadata.append(metadata or {})
        self.embedder.fit(self.documents)
        self._salvar()
    
    def search(self, query: str, top_k: int = 5) -> List[Tuple[str, float, dict]]:
        """Busca documentos similares à query."""
        if not self.documents:
            return []
        
        scores = []
        for i, doc in enumerate(self.documents):
            score = self.embedder.similarity(query, doc)
            scores.append((doc, score, self.metadata[i]))
        
        # Ordena por similaridade (maior primeiro)
        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:top_k]
    
    def limpar(self):
        """Limpa todos os documentos e embeddings."""
        self.documents = []
        self.metadata = []
        self.embedder = SimpleEmbedder()
        if EMBEDDINGS_FILE.exists():
            EMBEDDINGS_FILE.unlink()
    
    def estatisticas(self) -> dict:
        """Retorna estatísticas do índice."""
        return {
            "total_documentos": len(self.documents),
            "vocabulario_size": len(self.embedder.vocabulary)
        }

# Instância global
search_engine = SemanticSearch()

if __name__ == "__main__":
    # Teste (limpa dados antigos primeiro)
    search_engine.limpar()
    search_engine.add_document("Kael é um agente autônomo de IA", {"tipo": "descricao"})
    search_engine.add_document("O Kael cria jogos em Godot e Roblox", {"tipo": "capacidade"})
    search_engine.add_document("Python é a linguagem principal do backend", {"tipo": "tecnologia"})
    
    resultados = search_engine.search("agente inteligente")
    print("=== Busca: 'agente inteligente' ===")
    for doc, score, meta in resultados:
        print(f"  [{score:.3f}] {doc} ({meta})")
    
    print("\n=== Estatísticas ===")
    print(search_engine.estatisticas())
