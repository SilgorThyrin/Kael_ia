"""Detector de intenções usando LLM para compreensão de linguagem natural."""
import json
from .api_caller import chamar_llm

INTENT_SYSTEM_PROMPT = """Você é um classificador de intenções para o assistente Kael.
Analise a mensagem do usuário e determine qual ação deve ser tomada.

Categorias disponíveis:
- criar_codigo: Criar scripts, programas, jogos, funções
- pesquisar: Buscar informações na internet (Wikipedia, Brave, DuckDuckGo)
- calcular: Operações matemáticas
- traduzir: Tradução de textos
- executar: Rodar comandos ou scripts existentes
- analisar: Analisar código, arquivos, projetos
- gerenciar_git: Operações Git (commit, push, pull, status)
- gerenciar_backup: Criar ou listar backups
- gerenciar_secret: Adicionar ou listar chaves API
- gerar_imagem: Criar imagens com IA
- gerar_resumo: Resumir textos ou arquivos
- clima: Consultar previsão do tempo
- lembrete: Criar ou listar lembretes
- corrigir_codigo: Corrigir bugs/erros em arquivos ou projetos
- atualizar_codigo: Atualizar/melhorar/refatorar arquivos ou projetos
- conversa: Conversa casual, perguntas gerais

Retorne APENAS um JSON com esta estrutura:
{
    "intent": "categoria",
    "confidence": 0.0-1.0,
    "params": {"chave": "valor"}
}

Exemplos:
"crie um jogo da velha" → {"intent": "criar_codigo", "confidence": 0.95, "params": {"objetivo": "jogo da velha"}}
"pesquise sobre Python" → {"intent": "pesquisar", "confidence": 0.9, "params": {"query": "Python"}}
"quanto é 15 * 7" → {"intent": "calcular", "confidence": 0.95, "params": {"expressao": "15 * 7"}}
"traduza hello world para português" → {"intent": "traduzir", "confidence": 0.9, "params": {"texto": "hello world", "idioma": "pt"}}
"qual o clima em São Paulo" → {"intent": "clima", "confidence": 0.95, "params": {"cidade": "São Paulo"}}
"corrija o bug no arquivo main.py" → {"intent": "corrigir_codigo", "confidence": 0.9, "params": {"alvo": "main.py"}}
"atualize o projeto para usar tipagem" → {"intent": "atualizar_codigo", "confidence": 0.9, "params": {"alvo": "projeto"}}
"""

def detectar_intencao(mensagem: str) -> dict:
    """Detecta a intenção da mensagem usando LLM."""
    try:
        resposta = chamar_llm(
            [{"role": "system", "content": INTENT_SYSTEM_PROMPT},
             {"role": "user", "content": mensagem}],
            max_tokens=150,
            temperature=0.3
        )
        
        # Extrair JSON da resposta
        if "{" in resposta and "}" in resposta:
            json_str = resposta[resposta.find("{"):resposta.rfind("}")+1]
            resultado = json.loads(json_str)
            return resultado
        
        return {"intent": "conversa", "confidence": 0.5, "params": {}}
    
    except Exception as e:
        print(f"⚠️ Erro ao detectar intenção: {e}")
        return {"intent": "conversa", "confidence": 0.5, "params": {}}

def deve_ativar_autonomo(intent: dict) -> bool:
    """Determina se a intenção deve ativar o modo autônomo."""
    intents_autonomos = ["criar_codigo", "executar", "analisar"]
    return (
        intent.get("intent") in intents_autonomos and
        intent.get("confidence", 0) >= 0.7
    )

if __name__ == "__main__":
    testes = [
        "crie um jogo da velha em Python",
        "pesquise sobre inteligência artificial",
        "quanto é 25 * 4 + 10",
        "traduza good morning para espanhol",
        "analise o código do projeto",
        "faça um backup dos meus arquivos",
        "qual a previsão do tempo em São Paulo",
        "crie um lembrete para amanhã às 10h"
    ]
    
    for teste in testes:
        resultado = detectar_intencao(teste)
        print(f"\n'{teste}'")
        print(f"→ {json.dumps(resultado, indent=2, ensure_ascii=False)}")
