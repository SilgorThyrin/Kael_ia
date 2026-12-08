"""Busca semântica usando TF-IDF e cosseno."""
import math
import re
from collections import Counter
from pathlib import Path

class SemanticSearch:
    def __init__(self):
        self.corpus = []
        self.corpus_tfidf = []
        self.idf = {}
        
    def _tokenize(self, text: str) -> list:
        """Tokeniza texto em palavras."""
        text = text.lower()
        text = re.sub(r'[^\w\s]', ' ', text)
        tokens = text.split()
        return [t for t in tokens if len(t) > 2]
    
    def _compute_tf(self, tokens: list) -> dict:
        """Calcula Term Frequency."""
        tf = Counter(tokens)
        total = len(tokens)
        return {term: count/total for term, count in tf.items()}
    
    def _compute_idf(self):
        """Calcula Inverse Document Frequency."""
        df = Counter()
        for doc_tokens in self.corpus:
            unique_tokens = set(doc_tokens)
            for token in unique_tokens:
                df[token] += 1
        
        n_docs = len(self.corpus)
        self.idf = {term: math.log(n_docs / (1 + count)) for term, count in df.items()}
    
    def _compute_tfidf(self, tf: dict) -> dict:
        """Calcula TF-IDF."""
        return {term: tf_val * self.idf.get(term, 0) for term, tf_val in tf.items()}
    
    def add_document(self, text: str):
        """Adiciona documento ao corpus."""
        tokens = self._tokenize(text)
        self.corpus.append(tokens)
        self._compute_idf()
        
        self.corpus_tfidf = []
        for doc_tokens in self.corpus:
            tf = self._compute_tf(doc_tokens)
            tfidf = self._compute_tfidf(tf)
            self.corpus_tfidf.append(tfidf)
    
    def _cosine_similarity(self, vec1: dict, vec2: dict) -> float:
        """Calcula similaridade cosseno."""
        all_terms = set(vec1.keys()) | set(vec2.keys())
        
        dot_product = sum(vec1.get(term, 0) * vec2.get(term, 0) for term in all_terms)
        magnitude1 = math.sqrt(sum(val**2 for val in vec1.values()))
        magnitude2 = math.sqrt(sum(val**2 for val in vec2.values()))
        
        if magnitude1 == 0 or magnitude2 == 0:
            return 0.0
        
        return dot_product / (magnitude1 * magnitude2)
    
    def search(self, query: str, top_k: int = 3) -> list:
        """Busca documentos mais similares."""
        if not self.corpus:
            return []
        
        query_tokens = self._tokenize(query)
        query_tf = self._compute_tf(query_tokens)
        query_tfidf = self._compute_tfidf(query_tf)
        
        similarities = []
        for i, doc_tfidf in enumerate(self.corpus_tfidf):
            similarity = self._cosine_similarity(query_tfidf, doc_tfidf)
            similarities.append((i, similarity))
        
        similarities.sort(key=lambda x: x[1], reverse=True)
        return similarities[:top_k]

semantic_search = SemanticSearch()
