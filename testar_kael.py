#!/usr/bin/env python3
"""Teste completo do Kael"""

import sys
import os
import importlib.util
from pathlib import Path

BASE = Path(__file__).resolve().parent

def testar_modulo(caminho, descricao):
    """Testa se um módulo pode ser importado"""
    try:
        spec = importlib.util.spec_from_file_location("modulo", caminho)
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        print(f"✅ {descricao}: OK")
        return True
    except Exception as e:
        print(f"❌ {descricao}: {e}")
        return False

def testar_plugins():
    """Testa todos os plugins"""
    print("\n" + "="*60)
    print("TESTE DE PLUGINS")
    print("="*60)
    
    plugins_dir = BASE / "plugins"
    plugins = sorted([f.stem for f in plugins_dir.glob("plugin_*.py")])
    
    resultados = []
    for plugin_nome in plugins:
        caminho = plugins_dir / f"{plugin_nome}.py"
        sucesso = testar_modulo(caminho, f"Plugin {plugin_nome}")
        resultados.append((plugin_nome, sucesso))
    
    print(f"\n📊 Total: {len(plugin)} plugins")
    print(f"✅ OK: {sum(1 for _, s in resultados if s)}")
    print(f"❌ Erro: {sum(1 for _, s in resultados if not s)}")
    
    return resultados

def testar_core():
    """Testa módulos core"""
    print("\n" + "="*60)
    print("TESTE DE MÓDULOS CORE")
    print("="*60)
    
    modulos = [
        ("core/api_caller.py", "API Caller"),
        ("core/cache_llm.py", "Cache LLM"),
        ("core/vector_store.py", "Vector Store"),
        ("core/secrets_vault.py", "Secrets Vault"),
        ("core/dependency_checker.py", "Dependency Checker"),
        ("core/semantic_search.py", "Semantic Search"),
        ("core/scheduler.py", "Scheduler"),
        ("core/structured_logger.py", "Structured Logger"),
        ("core/rate_limiter.py", "Rate Limiter"),
    ]
    
    resultados = []
    for caminho, descricao in modulos:
        sucesso = testar_modulo(BASE / caminho, descricao)
        resultados.append((descricao, sucesso))
    
    print(f"\n📊 Total: {len(modulos)} módulos")
    print(f"✅ OK: {sum(1 for _, s in resultados if s)}")
    print(f"❌ Erro: {sum(1 for _, s in resultados if not s)}")
    
    return resultados

def testar_estrutura():
    """Testa estrutura de diretórios"""
    print("\n" + "="*60)
    print("TESTE DE ESTRUTURA")
    print("="*60)
    
    diretorios = [
        "plugins",
        "core",
        "agents",
        "skills",
        "routes",
        "data",
        "docs",
        "web",
        "android_assist"
    ]
    
    for diretorio in diretorios:
        caminho = BASE / diretorio
        if caminho.exists():
            arquivos = list(caminho.rglob("*"))
            print(f"✅ {diretorio}/ ({len(arquivos)} arquivos)")
        else:
            print(f"❌ {diretorio}/ não existe")

def testar_apis():
    """Testa configuração de APIs"""
    print("\n" + "="*60)
    print("TESTE DE CONFIGURAÇÃO DE APIS")
    print("="*60)
    
    apis_dir = BASE / "apis"
    if apis_dir.exists():
        apis = list(apis_dir.glob("*.json"))
        print(f"📊 APIs configuradas: {len(apis)}")
        for api in apis:
            print(f"  • {api.stem}")
    else:
        print("❌ Diretório apis/ não existe")

if __name__ == "__main__":
    print("🤖 KAEL - TESTE COMPLETO")
    print("="*60)
    
    testar_estrutura()
    testar_apis()
    testar_core()
    testar_plugins()
    
    print("\n" + "="*60)
    print("✅ TESTE CONCLUÍDO")
    print("="*60)
