"""Motor de auto-evolução: pesquisa ativamente por melhorias e registra os insights."""
from __future__ import annotations
import urllib.request
import urllib.parse
import re
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
APRENDIZADO_FILE = BASE_DIR / "data" / "aprendizado_kael.json"

def pesquisar_duckduckgo(query: str, max_resultados: int = 3) -> list:
    """Busca leve e sem dependências externas via HTML do DuckDuckGo."""
    url = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(query)
    # User-Agent para evitar bloqueios simples
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
    try:
        print(f"[DEBUG] Iniciando requisição para: {url}")
        html = urllib.request.urlopen(req, timeout=10).read().decode('utf-8')
        print(f"[DEBUG] Requisição concluída. Tamanho do HTML: {len(html)} bytes")
        # Extrai snippets de resultado
        snippets = re.findall(r'<a class="result__snippet[^>]*>(.*?)</a>', html, re.IGNORECASE | re.DOTALL)
        # Limpa tags HTML restantes
        clean_snippets = [re.sub(r'<[^>]+>', '', s).replace('&quot;', '"').strip() for s in snippets[:max_resultados]]
        return [s for s in clean_snippets if len(s) > 20] # Filtra resultados muito curtos/vazios
    except Exception as e:
        return [f"Erro na busca: {e}"]

def evoluir(topico: str) -> str:
    """Pesquisa sobre um tópico e salva no histórico de evolução."""
    query = f"melhorar {topico} performance termux python roblox luau otimização"
    print(f"🔍 Kael está pesquisando ativamente sobre: '{topico}'...")
    
    insights = pesquisar_duckduckgo(query, max_resultados=3)
    
    registro_evolucao = {
        "topico": topico,
        "query_usada": query,
        "insights_encontrados": insights,
        "proxima_acao_sugerida": "Revisar scripts ou configurações com base nestes dados."
    }

    # Carrega ou inicializa o arquivo de aprendizado
    if APRENDIZADO_FILE.exists():
        try:
            with open(APRENDIZADO_FILE, 'r', encoding='utf-8') as f:
                dados = json.load(f)
        except json.JSONDecodeError:
            dados = {"historico_evolucao": []}
    else:
        dados = {"historico_evolucao": []}

    # Garante que é uma lista
    if "historico_evolucao" not in dados:
        dados["historico_evolucao"] = []

    dados["historico_evolucao"].append(registro_evolucao)

    # Salva de volta
    with open(APRENDIZADO_FILE, 'w', encoding='utf-8') as f:
        json.dump(dados, f, indent=2, ensure_ascii=False)

    return f"✅ Evolução registrada! {len(insights)} insights sobre '{topico}' salvos em aprendizado_kael.json."

if __name__ == "__main__":
    # Exemplo de uso: pesquisar como melhorar a inferência local
    print(evoluir("inferência local e economia de RAM"))
