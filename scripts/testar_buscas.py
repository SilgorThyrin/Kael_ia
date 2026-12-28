#!/usr/bin/env python3
"""Testa todos os plugins de busca."""

import sys
sys.path.insert(0, '/data/data/com.termux/files/home/Kael_ia')

from plugins.plugin_busca_avancada import buscar

consultas_teste = [
    "Python asyncio",
    "Inteligência Artificial",
    "Flask web framework",
    "Godot game engine",
    "Linux kernel",
    "Machine learning"
]

print("=" * 60)
print("🔍 TESTE DE BUSCA MULTI-FONTE")
print("=" * 60)

for consulta in consultas_teste:
    print(f"\n📝 Consulta: {consulta}")
    print("-" * 60)
    
    resultado = buscar(consulta)
    
    if resultado.get('sucesso'):
        print(f"✅ Fonte: {resultado['fonte']}")
        for i, res in enumerate(resultado['resultados'][:2], 1):
            titulo = res['titulo'][:60] + "..." if len(res['titulo']) > 60 else res['titulo']
            print(f"  {i}. {titulo}")
            print(f"     {res['resumo'][:100]}...")
    else:
        print(f"❌ Erro: {resultado.get('erro')}")

print("\n" + "=" * 60)
print("✅ Teste concluído")
print("=" * 60)
