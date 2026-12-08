"""Loop ReAct: Pensar -> Agir -> Observar -> Repetir."""
import json
import sys
from pathlib import Path

# Adiciona diretórios ao path
sys.path.insert(0, str(Path.home() / "Kael_ia"))
sys.path.insert(0, str(Path.home() / "Kael_ia" / "skills"))

from kael_executor import escrever_arquivo, executar_python, executar_comando


# Integração com skills de autonomia
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "core"))
try:
    from skill_watchdog import pode_executar_tarefa_pesada
    from skill_reinforcement import QTable, classificar_tarefa
    from cache_llm import buscar_cache, salvar_cache
    import sys as _vs_sys
    _vs_sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "core"))
    from vector_store import salvar_memoria, buscar_memorias

    AUTONOMIA_OK = True
    VECTOR_OK = True
except Exception as e:
    AUTONOMIA_OK = False
    VECTOR_OK = False
    print(f"⚠️ Skills de autonomia não carregaram: {e}")

def notificar_conclusao(titulo: str, mensagem: str):
    """Envia notificação push via intent do Android."""
    try:
        import subprocess
        subprocess.run(
            ['am', 'start', '-a', 'android.intent.action.VIEW',
             '-d', f'kael://notificacao?titulo={titulo}&msg={mensagem}'],
            timeout=5
        )
    except Exception:
        pass

MAX_ITERACOES = 8
DELAY = 15  # segundos entre iterações (evita rate limit)

# Prompt para o LLM
PROMPT_SISTEMA = """Você é o Kael, um agente autônomo que executa tarefas reais.

FERRAMENTAS DISPONÍVEIS:
- escrever_arquivo(caminho, conteudo): Cria/edita arquivo
- executar_python(caminho): Executa script Python
- executar_comando(cmd, args): Executa comando do sistema

REGRAS:
1. Use APENAS JSON válido
2. Caminhos absolutos: /data/data/com.termux/files/home/...
3. Se der erro, CORRIJA e tente novamente
4. Máximo 8 iterações
5. SEMPRE teste o código após criar

FORMATO DE RESPOSTA:
{
  "pensamento": "O que vou fazer e por quê",
  "acao": "escrever_arquivo|executar_python|executar_comando",
  "args": {...},
  "finalizar": false
}

Quando a tarefa estiver completa:
{
  "pensamento": "Resumo do que foi feito",
  "finalizar": true
}
"""

def pensar(objetivo: str, historico: list) -> dict:
    """Chama o LLM para decidir próxima ação."""
    try:
        from core.api_caller import chamar_llm
        
        messages = [
            {"role": "system", "content": PROMPT_SISTEMA},
            {"role": "user", "content": f"OBJETIVO: {objetivo}\n\nHISTÓRICO:\n{json.dumps(historico, indent=2)}"}
        ]
        
        resposta = chamar_llm(messages, temperature=0.3)
        
        # Extrai JSON da resposta
        json_match = resposta.find('{')
        if json_match >= 0:
            json_str = resposta[json_match:]
            brace_count = 0
            for i, char in enumerate(json_str):
                if char == '{':
                    brace_count += 1
                elif char == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        json_str = json_str[:i+1]
                        break
            return json.loads(json_str)
        
        return {"erro": "Resposta não contém JSON"}
    except Exception as e:
        return {"erro": f"Erro ao chamar LLM: {str(e)}"}

def executar(objetivo: str) -> dict:
    """Executa loop ReAct completo."""

    # === MEMÓRIA CONTEXTUAL: busca experiências passadas ===
    contexto_memoria = ""
    if VECTOR_OK:
        try:
            memorias = buscar_memorias(objetivo, limite=3)
            if memorias:
                contexto_memoria = "\n📚 Experiências passadas relevantes:\n"
                for m in memorias:
                    contexto_memoria += f"  - [{m['tipo']}] {m['texto']}\n"
        except Exception:
            pass

    print(f"\n🤖 KAEL AUTÔNOMO")
    print(f"🎯 Objetivo: {objetivo}{contexto_memoria}")
    print(f"🔄 Máximo de iterações: {MAX_ITERACOES}\n")
    
    historico = []
    
    for i in range(1, MAX_ITERACOES + 1):
        
        # Verifica recursos antes de chamar LLM
        if AUTONOMIA_OK:
            pode, motivo = pode_executar_tarefa_pesada()
            if not pode:
                print(f"⚠️ Recursos insuficientes: {motivo}")
                return {"sucesso": False, "erro": f"Recursos insuficientes: {motivo}", "iteracoes": i}
        print(f"[{i}/{MAX_ITERACOES}] 🧠 Pensando...")
        decisao = pensar(objetivo, historico)
        
        if "erro" in decisao:
            print(f"❌ Erro: {decisao['erro']}")
            return {"success": False, "error": decisao['erro'], "iteracoes": i}
        
        pensamento = decisao.get("pensamento", "")
        print(f"💭 {pensamento}")
        
        if decisao.get("finalizar"):
            print(f"✅ CONCLUÍDO: {pensamento}")
            return {"success": True, "resultado": pensamento, "iteracoes": i}
        
        acao = decisao.get("acao", "")
        args = decisao.get("args", {})
        
        print(f"🔧 {acao}({json.dumps(args, ensure_ascii=False)[:100]})")
        
        # Executa a ação
        if acao == "escrever_arquivo":
            resultado = escrever_arquivo(args.get("caminho", ""), args.get("conteudo", ""))
        elif acao == "executar_python":
            resultado = executar_python(args.get("caminho", ""))
        elif acao == "executar_comando":
            resultado = executar_comando(args.get("cmd", ""), args.get("args", []))
        else:
            resultado = {"success": False, "error": f"Ação desconhecida: {acao}"}
        
        print(f"{'✅' if resultado.get('success') else '❌'} {json.dumps(resultado, ensure_ascii=False)[:200]}")
        
        # Adiciona ao histórico
        
        # Registra aprendizado
        if AUTONOMIA_OK and resultado.get("success"):
            tipo = classificar_tarefa(objetivo)
            q_table = QTable()
            q_table.registrar_sucesso(tipo, acao)
            if VECTOR_OK:
                try:
                    salvar_memoria(f"Tarefa: {objetivo} | Ação: {acao} | Resultado: OK", tipo="acao")
                except Exception:
                    pass
        historico.append({
            "iteracao": i,
            "pensamento": pensamento,
            "acao": acao,
            "args": args,
            "resultado": resultado
        })
        
        if i < MAX_ITERACOES:
            import time
            time.sleep(DELAY)
    
    print(f"\n⚠️ Atingiu máximo de {MAX_ITERACOES} iterações")
    return {"success": False, "error": "Limite de iterações", "iteracoes": MAX_ITERACOES}

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python3 react_loop.py 'objetivo'")
        sys.exit(1)
    
    objetivo = sys.argv[1]
    resultado = executar(objetivo)
    print(json.dumps(resultado, indent=2, ensure_ascii=False))
