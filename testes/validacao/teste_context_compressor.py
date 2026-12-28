"""Testes do compressor de contexto."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from core.context_compressor import comprimir_historico, estatisticas_compressao

def teste_compressao_relevante():
    historico = [
        {"role": "user", "content": "Oi, tudo bem?"},
        {"role": "assistant", "content": "Tudo ótimo! Como posso ajudar?"},
        {"role": "user", "content": "Me explica como funciona o sistema de API do Groq"},
        {"role": "assistant", "content": "O Groq é um provedor de LLM muito rápido, usa a API compatível com OpenAI..."},
        {"role": "user", "content": "E sobre a NVIDIA? Tem algum modelo bom lá?"},
        {"role": "assistant", "content": "Sim, a NVIDIA tem o Nemotron e o Mistral Large na plataforma NIM."},
        {"role": "user", "content": "Voltando ao Groq, qual a chave de API que eu usei?"}, # Query atual relevante para Groq
    ]
    
    query = "qual a chave do Groq e como configurar"
    comprimido = comprimir_historico(historico, query, max_mensagens=4)
    
    # Deve manter a última mensagem (query) e a mensagem sobre Groq
    assert len(comprimido) <= 4, f"Deveria ter no máximo 4 mensagens, veio {len(comprimido)}"
    
    # Verificar se a mensagem sobre Groq foi mantida
    conteudo_junto = " ".join([m["content"] for m in comprimido]).lower()
    assert "groq" in conteudo_junto, "Deveria manter a mensagem relevante sobre Groq"
    
    stats = estatisticas_compressao(historico, comprimido)
    assert stats["reducao_percentual"] > 0, "Deveria ter alguma redução"
    print(f"ok compressao relevante (redução: {stats['reducao_percentual']}%)")

def teste_historico_curto():
    historico = [
        {"role": "user", "content": "Oi"},
        {"role": "assistant", "content": "Olá"}
    ]
    comprimido = comprimir_historico(historico, "tudo bem?")
    assert len(comprimido) == 2, "Histórico curto não deve ser alterado"
    print("ok historico curto")

if __name__ == "__main__":
    teste_compressao_relevante()
    teste_historico_curto()
    print("TODOS_OS_TESTES_COMPRESSOR_OK")
