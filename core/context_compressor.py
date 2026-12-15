"""Compressor de contexto leve (LLMSlim) baseado em relevância TF-IDF."""
import json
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
