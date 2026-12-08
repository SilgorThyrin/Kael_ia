"""Plugin de busca avançada com múltiplas fontes."""
import urllib.request
import urllib.parse
import json
import re

REGISTRO = {
    "nome": "Busca Avançada",
    "versao": "2.0",
    "descricao": "Busca web com múltiplas fontes (DuckDuckGo, Wikipedia, etc)",
    "comandos": ["/buscar", "/search", "/procurar"],
    "autor": "Kael"
}

def buscar_duckduckgo_instant(query: str) -> dict:
    """Busca via DuckDuckGo Instant Answer API."""
    try:
        url = f"https://api.duckduckgo.com/?q={urllib.parse.quote(query)}&format=json&no_html=1&skip_disambig=1"
        req = urllib.request.Request(url, headers={'User-Agent': 'Kael/2.0'})
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode())
            
            if data.get('Abstract'):
                return {
                    'sucesso': True,
                    'fonte': 'DuckDuckGo Instant',
                    'titulo': data.get('Heading', query),
                    'resumo': data['Abstract'],
                    'url': data.get('AbstractURL', '')
                }
            
            if data.get('Answer'):
                return {
                    'sucesso': True,
                    'fonte': 'DuckDuckGo Answer',
                    'titulo': data.get('Heading', query),
                    'resumo': data['Answer'],
                    'url': data.get('AbstractURL', '')
                }
            
            # Tenta Related Topics
            if data.get('RelatedTopics') and len(data['RelatedTopics']) > 0:
                primeiro = data['RelatedTopics'][0]
                if isinstance(primeiro, dict) and primeiro.get('Text'):
                    return {
                        'sucesso': True,
                        'fonte': 'DuckDuckGo Related',
                        'titulo': primeiro.get('FirstURL', '').split('/')[-1],
                        'resumo': primeiro['Text'],
                        'url': primeiro.get('FirstURL', '')
                    }
            
            return {'sucesso': False, 'erro': 'Nenhum resultado instantâneo'}
    except Exception as e:
        return {'sucesso': False, 'erro': str(e)}

def buscar_wikipedia(query: str) -> dict:
    """Busca via Wikipedia API."""
    try:
        # Primeiro busca o título mais relevante
        search_url = f"https://pt.wikipedia.org/w/api.php?action=query&list=search&srsearch={urllib.parse.quote(query)}&srlimit=1&format=json"
        req = urllib.request.Request(search_url, headers={'User-Agent': 'Kael/2.0'})
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode())
            
            if not data.get('query', {}).get('search'):
                return {'sucesso': False, 'erro': 'Nenhum artigo encontrado'}
            
            titulo = data['query']['search'][0]['title']
            
            # Busca o resumo do artigo
            summary_url = f"https://pt.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(titulo)}"
            req2 = urllib.request.Request(summary_url, headers={'User-Agent': 'Kael/2.0'})
            with urllib.request.urlopen(req2, timeout=5) as response2:
                summary_data = json.loads(response2.read().decode())
                
                if summary_data.get('extract'):
                    return {
                        'sucesso': True,
                        'fonte': 'Wikipedia PT',
                        'titulo': summary_data.get('title', titulo),
                        'resumo': summary_data['extract'],
                        'url': summary_data.get('content_urls', {}).get('desktop', {}).get('page', '')
                    }
                
                return {'sucesso': False, 'erro': 'Resumo não disponível'}
    except Exception as e:
        return {'sucesso': False, 'erro': str(e)}

def buscar_duckduckgo_html(query: str) -> dict:
    """Busca via DuckDuckGo Lite (HTML scraping)."""
    try:
        url = f"https://lite.duckduckgo.com/lite/?q={urllib.parse.quote(query)}"
        req = urllib.request.Request(url, headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        with urllib.request.urlopen(req, timeout=5) as response:
            html = response.read().decode('utf-8', errors='ignore')
            
            # Extrai resultados usando regex simples
            # Padrão: <a class="result-link" href="URL">TÍTULO</a>
            #         <td class="result-snippet">RESUMO</td>
            
            resultados = []
            
            # Encontra links de resultado
            links = re.findall(r'<a[^>]*class="result-link"[^>]*href="([^"]*)"[^>]*>(.*?)</a>', html, re.DOTALL)
            
            # Encontra snippets
            snippets = re.findall(r'<td[^>]*class="result-snippet"[^>]*>(.*?)</td>', html, re.DOTALL)
            
            for i, (url_result, titulo_html) in enumerate(links[:3]):
                if i < len(snippets):
                    # Limpa HTML dos títulos e snippets
                    titulo = re.sub(r'<[^>]+>', '', titulo_html).strip()
                    resumo = re.sub(r'<[^>]+>', '', snippets[i]).strip()
                    
                    if titulo and resumo:
                        resultados.append({
                            'titulo': titulo,
                            'resumo': resumo,
                            'url': url_result
                        })
            
            if resultados:
                return {
                    'sucesso': True,
                    'fonte': 'DuckDuckGo Web',
                    'resultados': resultados
                }
            
            return {'sucesso': False, 'erro': 'Nenhum resultado encontrado'}
    except Exception as e:
        return {'sucesso': False, 'erro': str(e)}

def buscar(query: str) -> dict:
    """Busca em múltiplas fontes."""
    
    # 1. Tenta DuckDuckGo Instant Answer
    resultado = buscar_duckduckgo_instant(query)
    if resultado.get('sucesso'):
        return {
            'sucesso': True,
            'fonte': resultado['fonte'],
            'resultados': [{
                'titulo': resultado['titulo'],
                'resumo': resultado['resumo'],
                'url': resultado.get('url', '')
            }]
        }
    
    # 2. Tenta Wikipedia
    resultado = buscar_wikipedia(query)
    if resultado.get('sucesso'):
        return {
            'sucesso': True,
            'fonte': resultado['fonte'],
            'resultados': [{
                'titulo': resultado['titulo'],
                'resumo': resultado['resumo'],
                'url': resultado.get('url', '')
            }]
        }
    
    # 3. Tenta DuckDuckGo HTML (último recurso)
    resultado = buscar_duckduckgo_html(query)
    if resultado.get('sucesso'):
        return {
            'sucesso': True,
            'fonte': resultado['fonte'],
            'resultados': resultado['resultados']
        }
    
    return {'sucesso': False, 'erro': 'Nenhuma fonte retornou resultados'}

def handler(comando: str, args: list) -> str:
    if not args:
        return "Uso: /buscar <consulta>\nExemplo: /buscar Python asyncio"
    
    query = ' '.join(args)
    resultado = buscar(query)
    
    if resultado.get('sucesso'):
        resposta = f"🔍 **Busca: {query}**\n"
        resposta += f"📚 Fonte: {resultado['fonte']}\n\n"
        
        for i, res in enumerate(resultado['resultados'][:5], 1):
            resposta += f"**{i}. {res['titulo']}**\n"
            resposta += f"{res['resumo']}\n"
            if res.get('url'):
                resposta += f"🔗 {res['url']}\n"
            resposta += "\n"
        
        return resposta.strip()
    else:
        return f"❌ Busca falhou: {resultado.get('erro', 'Erro desconhecido')}\n\nFontes tentadas:\n- DuckDuckGo Instant Answer\n- Wikipedia PT\n- DuckDuckGo Web"

if __name__ == "__main__":
    # Teste
    print("=== Teste 1: Python asyncio ===")
    resultado = buscar("Python asyncio")
    print(f"Sucesso: {resultado.get('sucesso')}")
    if resultado.get('sucesso'):
        print(f"Fonte: {resultado['fonte']}")
        for res in resultado['resultados'][:2]:
            print(f"  - {res['titulo'][:50]}...")
    
    print("\n=== Teste 2: Inteligência Artificial ===")
    resultado = buscar("Inteligência Artificial")
    print(f"Sucesso: {resultado.get('sucesso')}")
    if resultado.get('sucesso'):
        print(f"Fonte: {resultado['fonte']}")
        for res in resultado['resultados'][:2]:
            print(f"  - {res['titulo'][:50]}...")
    
    print("\n=== Teste 3: Flask web framework ===")
    resultado = buscar("Flask web framework")
    print(f"Sucesso: {resultado.get('sucesso')}")
    if resultado.get('sucesso'):
        print(f"Fonte: {resultado['fonte']}")
        for res in resultado['resultados'][:2]:
            print(f"  - {res['titulo'][:50]}...")
