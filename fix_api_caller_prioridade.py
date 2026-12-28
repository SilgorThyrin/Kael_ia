from pathlib import Path

f = Path("core/api_caller.py")
t = f.read_text(encoding="utf-8")

# Vamos garantir que a função chamar_llm tente o local PRIMEIRO
# Substituir a lógica de verificação de API para permitir fallback local mesmo sem chaves

old_check = '''if not candidatos:
        raise RuntimeError("Nenhuma API configurada (config_apis.json / api_funcional.json)")'''

new_check = '''# Se não houver APIs configuradas, não é um erro fatal se o motor local estiver disponível
    if not candidatos:
        print("⚠️ Nenhuma API de nuvem configurada. Usando apenas motor local.")
        # Não levantamos exceção aqui, deixamos o fluxo cair no fallback local'''

t = t.replace(old_check, new_check)

# Se a versão acima não bater exatamente, vamos fazer uma substituição mais genérica
if "Nenhuma API configurada" in t:
    t = t.replace('raise RuntimeError("Nenhuma API configurada (config_apis.json / api_funcional.json)")', 
                  'print("⚠️ Nenhuma API de nuvem configurada. O Kael usará apenas o motor local.")')
    
f.write_text(t, encoding="utf-8")
print("✅ api_caller.py corrigido para não travar na falta de chaves de API!")

# Verificar compilação
import py_compile
try:
    py_compile.compile(str(f), doraise=True)
    print("✅ Compilação OK!")
except Exception as e:
    print(f"❌ Erro de compilação: {e}")
