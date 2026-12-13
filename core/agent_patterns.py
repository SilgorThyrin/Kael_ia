"""Padrões de agentes adaptados do awesome-llm-apps para o Kael."""

class AgentPatterns:
    @staticmethod
    def mixture_of_agents(task, apis_config):
        """
        Mixture of Agents: múltiplos LLMs respondem, um agrega o melhor.
        Usa Groq (rápido) + Gemini (criativo) + NVIDIA (técnico).
        """
        from core.api_caller import APICaller
        caller = APICaller(apis_config)
        
        # Coleta respostas de múltiplos modelos
        responses = {}
        for provider in ["groq", "gemini", "nvidia"]:
            try:
                resp = caller.chamar(provider, task, temperature=0.3)
                responses[provider] = resp
            except:
                continue
        
        if not responses:
            return {"sucesso": False, "erro": "Nenhum modelo respondeu"}
        
        # Agrega respostas (pegar a mais completa)
        melhor = max(responses.values(), key=len)
        
        return {
            "sucesso": True,
            "resposta": melhor,
            "fontes": list(responses.keys()),
            "total_respostas": len(responses)
        }
    
    @staticmethod
    def corrective_rag(query, rag_local, web_search):
        """
        Corrective RAG: RAG que se auto-avalia e corrige.
        1. Busca no RAG local
        2. Avalia relevância
        3. Se fraca, busca na web e re-avalia
        """
        # 1. Busca inicial no RAG local
        resultados = rag_local.buscar(query, top_k=3)
        
        # 2. Avalia relevância (simples: verifica se há conteúdo)
        relevancia = len(resultados) > 0 and any(r.get("conteudo", "") for r in resultados)
        
        if not relevancia:
            # 3. Busca na web como fallback
            web_results = web_search.buscar(query, max_results=3)
            if web_results.get("sucesso"):
                # Converte web results para formato RAG
                for r in web_results["resultados"]:
                    resultados.append({
                        "conteudo": f"{r['titulo']}\n{r['snippet']}",
                        "fonte": r["url"]
                    })
        
        return {
            "sucesso": len(resultados) > 0,
            "resultados": resultados,
            "fonte": "rag_local" if relevancia else "web_fallback"
        }
    
    @staticmethod
    def toonify_prompt(prompt):
        """
        Toonify: reduz 30-60% de tokens preservando contexto.
        Remove redundâncias, simplifica linguagem, mantém estrutura.
        """
        import re
        
        # Simplificações comuns
        simplifications = {
            r'\bvery\s+': '',
            r'\breally\s+': '',
            r'\bjust\s+': '',
            r'\bactually\s+': '',
            r'\bbasically\s+': '',
            r'\bin order to\b': 'to',
            r'\butilize\b': 'use',
            r'\bimplement\b': 'add',
            r'\bdemonstrate\b': 'show',
        }
        
        optimized = prompt
        for pattern, replacement in simplifications.items():
            optimized = re.sub(pattern, replacement, optimized, flags=re.IGNORECASE)
        
        # Remove espaços duplos
        optimized = re.sub(r'\s+', ' ', optimized).strip()
        
        return {
            "original": len(prompt),
            "otimizado": len(optimized),
            "reducao": f"{100 - int(len(optimized)/len(prompt)*100)}%",
            "prompt": optimized
        }

if __name__ == "__main__":
    # Teste rápido
    print("🧪 Testando Toonify...")
    teste = "In order to implement a really very efficient algorithm, we need to utilize the best practices"
    resultado = AgentPatterns.toonify_prompt(teste)
    print(f"Original: {teste}")
    print(f"Otimizado: {resultado['prompt']}")
    print(f"Redução: {resultado['reducao']}")
