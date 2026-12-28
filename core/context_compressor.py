"""
Compressor de Contexto Nativo do Kael
Estratégia: Truncamento inteligente + priorização de memórias
Não depende de bibliotecas externas.
"""

class ContextCompressor:
    def __init__(self, max_chars: int = 12000):
        """
        max_chars: limite aproximado de caracteres (~3000 tokens, já que 1 token ≈ 4 chars)
        """
        if isinstance(max_chars, bool) or not isinstance(max_chars, int) or max_chars <= 0:
            raise ValueError("max_chars deve ser um inteiro positivo.")
        self.max_chars = max_chars
    
    def estimate_tokens(self, text: str) -> int:
        """Estima quantidade de tokens (1 token ≈ 4 caracteres em português/inglês)"""
        return len(text) // 4
    
    def truncate_history(self, history: list, max_messages: int = 5) -> list:
        """Mantém apenas as últimas N mensagens do histórico"""
        return history[-max_messages:] if len(history) > max_messages else history
    
    def truncate_memories(self, memories: list, max_memories: int = 3) -> list:
        """Mantém apenas as top N memórias mais relevantes"""
        return memories[:max_memories] if len(memories) > max_memories else memories
    
    def build_context(self, user_message: str, history: list, memories: list, 
                     system_prompt: str = "") -> str:
        """
        Constrói o contexto final respeitando o limite de caracteres.
        Sistema e mensagem atual sao obrigatorios; memorias precedem o historico.
        """
        current = f"=== MENSAGEM ATUAL ===\nUsuário: {user_message}"
        mandatory_parts = []
        if system_prompt:
            mandatory_parts.append(f"=== SISTEMA ===\n{system_prompt}")
        mandatory_parts.append(current)
        full_context = "\n\n".join(mandatory_parts)
        if len(full_context) > self.max_chars:
            raise ValueError(
                "O prompt de sistema e a mensagem atual excedem o limite de contexto."
            )
        
        optional_parts = []
        if memories:
            mem_text = "\n".join([
                f"[{m.get('category', 'geral')}] {m['content']}" 
                for m in memories
            ])
            optional_parts.append(f"=== MEMÓRIAS RELEVANTES ===\n{mem_text}")
        
        if history:
            hist_lines = []
            for msg in history:
                role = "Usuário" if msg.get('role') == 'user' else "Kael"
                hist_lines.append(f"{role}: {msg.get('content', '')}")
            optional_parts.append("=== HISTÓRICO RECENTE ===\n" + "\n".join(hist_lines))

        for section in optional_parts:
            separator = "\n\n"
            available = self.max_chars - len(full_context) - len(separator)
            if len(section) <= available:
                full_context += separator + section
                continue
            if available > 0:
                marker = "\n...[contexto truncado]..."
                if available > len(marker):
                    section = section[:available - len(marker)] + marker
                else:
                    section = section[:available]
                full_context += separator + section
            break
        
        tokens_estimados = self.estimate_tokens(full_context)
        print(f"[COMPRESSOR] Contexto final: ~{tokens_estimados} tokens ({len(full_context)} chars)")
        
        return full_context
    
    def compress(self, text: str) -> str:
        """Compressão simples por truncamento (fallback)"""
        if len(text) <= self.max_chars:
            return text
        marker = "\n...[truncado]..."
        if self.max_chars <= len(marker):
            return marker[:self.max_chars]
        return text[:self.max_chars - len(marker)] + marker


# Teste rápido
if __name__ == "__main__":
    compressor = ContextCompressor(max_chars=12000)
    
    historico = [
        {"role": "user", "content": "Olá"},
        {"role": "assistant", "content": "Oi! Como posso ajudar?"},
    ]
    memorias = [
        {"category": "cronograma", "content": "Cronograma de 3 dias para Ecos de Aethelgard"},
    ]
    
    contexto = compressor.build_context(
        user_message="Crie um novo cronograma",
        history=historico,
        memories=memorias,
        system_prompt="Você é o Kael, agente de desenvolvimento de jogos."
    )
    
    print("\n=== CONTEXTO GERADO ===")
    print(contexto)
    print(f"\nTokens estimados: {compressor.estimate_tokens(contexto)}")


# === API nova LLMSlim (relevancia TF-IDF) — coexiste com a classe original ===
from typing import List, Dict
from core.memoria_vetorial import _tokenizar, _tf_idf_vetor, _similaridade_cosseno

def comprimir_historico(historico: List[Dict[str, str]], query_atual: str, max_mensagens: int = 10) -> List[Dict[str, str]]:
    """
    Comprime o histórico de chat mantendo apenas o que é relevante para a query atual.
    
    Estratégia:
    1. Sempre mantém as últimas 3 mensagens (para preservar o fluxo da conversa).
    2. Calcula a similaridade TF-IDF entre a query atual e cada mensagem do histórico.
    3. Mantém mensagens com similaridade > 0.15 até atingir o limite máximo.
    4. Preserva a ordem cronológica original.
    """
    if not historico or len(historico) <= 3:
        return historico

    query_tokens = _tokenizar(query_atual)
    
    # Calcular IDF baseado apenas no histórico atual (contexto local)
    todos_tokens = []
    for msg in historico:
        texto = f"{msg.get('role', '')} {msg.get('content', '')}"
        todos_tokens.append(_tokenizar(texto))
    
    # IDF simplificado para o contexto atual
    from collections import Counter
    import math
    N = len(todos_tokens)
    freq_documento = Counter()
    for tokens in todos_tokens:
        freq_documento.update(set(tokens))
    idf = {token: math.log((N + 1) / (freq + 1)) + 1 for token, freq in freq_documento.items()}
    
    query_vetor = _tf_idf_vetor(query_tokens, idf)
    
    mensagens_com_score = []
    for i, msg in enumerate(historico):
        texto = f"{msg.get('role', '')} {msg.get('content', '')}"
        tokens = _tokenizar(texto)
        doc_vetor = _tf_idf_vetor(tokens, idf)
        score = _similaridade_cosseno(query_vetor, doc_vetor)
        mensagens_com_score.append((i, msg, score))
    
    # Ordenar por score (decrescente)
    mensagens_com_score.sort(key=lambda x: x[2], reverse=True)
    
    # Selecionar: últimas 3 + melhores scores até o limite
    indices_selecionados = set()
    
    # 1. Sempre manter as últimas 3
    for i in range(max(0, len(historico) - 3), len(historico)):
        indices_selecionados.add(i)
    
    # 2. Adicionar por relevância até atingir o limite
    for idx, msg, score in mensagens_com_score:
        if len(indices_selecionados) >= max_mensagens:
            break
        if score > 0.15:  # Threshold de relevância
            indices_selecionados.add(idx)
    
    # Reconstruir histórico na ordem original
    historico_comprimido = [
        msg for i, msg in enumerate(historico) if i in indices_selecionados
    ]
    
    return historico_comprimido

def estatisticas_compressao(original: List[Dict], comprimido: List[Dict]) -> Dict:
    """Retorna estatísticas de quanto foi comprimido."""
    total_original = sum(len(msg.get('content', '')) for msg in original)
    total_comprimido = sum(len(msg.get('content', '')) for msg in comprimido)
    
    if total_original == 0:
        return {"reducao_percentual": 0.0, "mensagens_removidas": 0}
    
    reducao = ((total_original - total_comprimido) / total_original) * 100
    return {
        "mensagens_originais": len(original),
        "mensagens_comprimidas": len(comprimido),
        "mensagens_removidas": len(original) - len(comprimido),
        "chars_originais": total_original,
        "chars_comprimidos": total_comprimido,
        "reducao_percentual": round(reducao, 1)
    }
