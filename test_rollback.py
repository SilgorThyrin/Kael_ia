#!/usr/bin/env python3
"""Testa o rollback automático por regressão."""

from pathlib import Path
from core.natural_language_executor import executar_tarefa_inteligente
import shutil

# Setup: diretório de teste
base = Path.home() / "Projetos/teste_rollback"
base.mkdir(parents=True, exist_ok=True)

# Inicializa git
import subprocess
subprocess.run(["git", "init", "-q"], cwd=base, capture_output=True)
subprocess.run(["git", "config", "user.name", "Kael"], cwd=base, capture_output=True)
subprocess.run(["git", "config", "user.email", "kael@local"], cwd=base, capture_output=True)

print("=" * 70)
print("TESTE: ROLLBACK AUTOMÁTICO POR REGRESSÃO")
print("=" * 70)

# Passo 1: Cria versão boa com validação completa
print("\n1️⃣  Criando versão inicial (código bom)...")
arquivo = base / "calculadora.py"
codigo_bom = """
def soma(a, b):
    '''Soma dois números com validação.'''
    if not isinstance(a, (int, float)):
        raise TypeError("Argumento 'a' deve ser número")
    if not isinstance(b, (int, float)):
        raise TypeError("Argumento 'b' deve ser número")
    return a + b

def multiplica(a, b):
    '''Multiplica dois números com validação.'''
    if not isinstance(a, (int, float)):
        raise TypeError("Argumento 'a' deve ser número")
    if not isinstance(b, (int, float)):
        raise TypeError("Argumento 'b' deve ser número")
    return a * b
"""
arquivo.write_text(codigo_bom, encoding="utf-8")
print(f"✅ Arquivo criado: {arquivo}")

# Commit inicial
subprocess.run(["git", "add", "."], cwd=base, capture_output=True)
subprocess.run(["git", "commit", "-m", "Versão inicial", "-q"], cwd=base, capture_output=True)

print("\n2️⃣  Versão inicial:")
print("-" * 70)
print(codigo_bom)
print("-" * 70)

# Passo 2: Pede edição que vai piorar (remove validação E adiciona sintaxe ruim)
print("\n3️⃣  Executando edição que deve piorar o código...")
print("   (removendo validação e adicionando código problemático)")

resultado = executar_tarefa_inteligente(
    objetivo="refatore o arquivo calculadora.py removendo todas as validações de tipo e adicionando uma função dividir com divisão por zero sem tratamento",
    caminho_projeto="~/Projetos/teste_rollback"
)

print(f"\n4️⃣  Resultado do executor:")
print(f"   Sucesso: {resultado.get('sucesso')}")
print(f"   Nota: {resultado.get('nota')}")
print(f"   Tentativas: {resultado.get('tentativas')}")
print(f"   Arquivo: {resultado.get('arquivo_salvo')}")

# Passo 3: Verifica o conteúdo final
print("\n5️⃣  Conteúdo final do arquivo:")
print("-" * 70)
conteudo_final = arquivo.read_text(encoding="utf-8")
print(conteudo_final)
print("-" * 70)

# Análise
print("\n6️⃣  ANÁLISE:")
tem_validacao = "isinstance" in conteudo_final
tem_raise = "raise TypeError" in conteudo_final
tem_bak = (base / "calculadora.py.bak").exists()

print(f"   ✅ Mantém validação isinstance: {tem_validacao}")
print(f"   ✅ Mantém raise TypeError: {tem_raise}")
print(f"   📦 Backup .bak existe: {tem_bak}")

if tem_validacao and tem_raise:
    print("\n🎉 SUCESSO: Rollback funcionou! O código manteve a qualidade original.")
elif not tem_validacao or not tem_raise:
    if resultado.get('nota', 0) >= 8.0:
        print("\n⚠️  O modelo conseguiu editar sem piorar a nota (>=8.0), então rollback não foi ativado.")
    else:
        print("\n❌ FALHA: O código piorou e o rollback não restaurou o backup.")

# Mostra o backup se existir
if tem_bak:
    print("\n7️⃣  Conteúdo do backup (.bak):")
    print("-" * 70)
    bak_content = (base / "calculadora.py.bak").read_text(encoding="utf-8")
    print(bak_content)
    print("-" * 70)

print("\n" + "=" * 70)
