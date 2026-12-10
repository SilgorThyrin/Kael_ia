from pathlib import Path
import subprocess

p = Path("core/natural_language_executor.py")
code = p.read_text(encoding="utf-8")

# 1. Garante que os imports estão no topo
if "from core.kael_memory import memory" not in code:
    code = code.replace(
        "from core.notificador import enviar_notificacao_conclusao",
        "from core.notificador import enviar_notificacao_conclusao\nfrom core.kael_memory import memory\nfrom datetime import datetime"
    )
    print("✅ Imports de memória adicionados.")

# 2. Injeta o código de salvamento antes do return final da função
memory_code = """
    # === SALVAMENTO AUTOMÁTICO NA MEMÓRIA ===
    if resultado.get("sucesso"):
        try:
            memory.add_short_term(
                context=objetivo,
                task_type="tarefa_inteligente",
                result=str(resultado.get("resultado", ""))[:500],
                metadata={
                    "nota": resultado.get("nota"),
                    "tentativas": resultado.get("tentativas"),
                    "arquivo": resultado.get("arquivo_salvo"),
                    "timestamp": datetime.now().isoformat()
                }
            )
        except Exception as e:
            print(f"⚠️ Erro ao salvar na memória: {e}")
    # ========================================

"""

if "memory.add_short_term" not in code:
    # Tenta achar o return no formato de linha única
    target1 = 'return {"sucesso": resultado["sucesso"]'
    # Tenta achar o return no formato multi-linha
    target2 = 'return {\n        "sucesso": resultado["sucesso"]'
    
    if target1 in code:
        code = code.replace(target1, memory_code + "    " + target1, 1)
        print("✅ Código de memória injetado (formato 1).")
    elif target2 in code:
        code = code.replace(target2, memory_code + "    " + target2, 1)
        print("✅ Código de memória injetado (formato 2).")
    else:
        print("⚠️ Não encontrei o ponto exato do return para injetar.")
else:
    print("ℹ️ Código de memória já está presente.")

p.write_text(code, encoding="utf-8")

# 3. Valida a compilação
r = subprocess.run(["python3", "-m", "py_compile", "core/natural_language_executor.py"], capture_output=True, text=True)
if r.returncode == 0:
    print("✅ Compilação OK! Executor integrado com sucesso.")
else:
    print("❌ Erro de compilação:")
    print(r.stderr)
