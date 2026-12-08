#!/usr/bin/env python3
"""Testa o sistema Kael completo."""

import sys
import os

# Adiciona caminho
sys.path.insert(0, '/data/data/com.termux/files/home/Kael_ia')

print("=" * 60)
print("🔍 TESTE DO SISTEMA KAEL")
print("=" * 60)

# Teste 1: Import dos módulos core
print("\n📦 Teste 1: Import de módulos core")
print("-" * 60)

modulos_core = [
    ("core.api_caller", "API Caller"),
    ("core.cache_llm", "Cache LLM"),
    ("core.vector_store", "Vector Store"),
    ("core.secrets_vault", "Secrets Vault"),
    ("core.semantic_search", "Semantic Search"),
    ("core.scheduler", "Scheduler"),
    ("core.structured_logger", "Structured Logger"),
    ("core.rate_limiter", "Rate Limiter"),
]

for modulo, nome in modulos_core:
    try:
        __import__(modulo)
        print(f"✅ {nome}")
    except Exception as e:
        print(f"❌ {nome}: {str(e)[:50]}")

# Teste 2: Plugins
print("\n🔌 Teste 2: Plugins disponíveis")
print("-" * 60)

import glob
plugins_dir = '/data/data/com.termux/files/home/Kael_ia/plugins'
plugins = glob.glob(f'{plugins_dir}/plugin_*.py')
plugins = [os.path.basename(p).replace('.py', '') for p in plugins]

print(f"Total de plugins: {len(plugins)}")
for plugin in sorted(plugins):
    print(f"  • {plugin}")

# Teste 3: Funcionalidades específicas
print("\n🧪 Teste 3: Funcionalidades")
print("-" * 60)

# Testa calculadora
try:
    from plugins.plugin_calculadora import handler
    resultado = handler('calculadora', '/calc', ['2', '+', '2'])
    print(f"✅ Calculadora: {resultado[:80]}...")
except Exception as e:
    print(f"❌ Calculadora: {e}")

# Testa git
try:
    from plugins.plugin_git import handler
    resultado = handler('git', '/git', ['status'])
    print(f"✅ Git: {resultado[:80]}...")
except Exception as e:
    print(f"❌ Git: {e}")

# Testa lembrete
try:
    from plugins.plugin_lembrete import handler
    resultado = handler('lembrete', '/lembrete', ['5', 'Teste'])
    print(f"✅ Lembrete: {resultado[:80]}...")
except Exception as e:
    print(f"❌ Lembrete: {e}")

print("\n" + "=" * 60)
print("✅ TESTE CONCLUÍDO")
print("=" * 60)
