#!/usr/bin/env python3
"""Testa todos os plugins de busca disponíveis."""

import sys
sys.path.insert(0, '/data/data/com.termux/files/home/Kael_ia')

print("=" * 70)
print("🔍 TESTE COMPLETO - PLUGINS DE BUSCA")
print("=" * 70)

# 1. Plugin Busca Avançada (DuckDuckGo + Wikipedia)
print("\n📦 1. Plugin Busca Avançada")
print("-" * 70)
try:
    from plugins.plugin_busca_avancada import handler
    resultado = handler("/buscar", ["Python asyncio"])
    print(resultado[:300])
    print("✅ Funcionando")
except Exception as e:
    print(f"❌ Erro: {e}")

# 2. Plugin Wikipedia
print("\n📦 2. Plugin Wikipedia")
print("-" * 70)
try:
    from plugins.plugin_pesquisa_wikipedia import handler
    resultado = handler("/wiki", ["Inteligência Artificial"])
    print(resultado[:300])
    print("✅ Funcionando")
except Exception as e:
    print(f"❌ Erro: {e}")

# 3. Plugin Brave Search (se configurado)
print("\n📦 3. Plugin Brave Search")
print("-" * 70)
try:
    from plugins.plugin_pesquisa_brave import handler
    resultado = handler("/brave", ["Flask web framework"])
    if "BRAVE_API_KEY não configurada" in resultado:
        print("⚠️  API key não configurada (obtenha em brave.com/search/api)")
    else:
        print(resultado[:300])
        print("✅ Funcionando")
except Exception as e:
    print(f"❌ Erro: {e}")

# 4. Plugin DuckDuckGo original
print("\n📦 4. Plugin DuckDuckGo (original)")
print("-" * 70)
try:
    from plugins.plugin_pesquisa import handler
    resultado = handler("/pesquisar", ["Machine learning"])
    print(resultado[:300])
    print("✅ Funcionando")
except Exception as e:
    print(f"❌ Erro: {e}")

print("\n" + "=" * 70)
print("📊 RESUMO")
print("=" * 70)
print("✅ Busca Avançada: Multi-fonte (recomendado)")
print("✅ Wikipedia: Artigos enciclopédicos")
print("⚠️  Brave Search: Requer API key")
print("⚠️  DuckDuckGo: Apenas respostas instantâneas")
print("=" * 70)
