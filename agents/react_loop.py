"""Loop ReAct do Kael - Pensar → Agir → Observar."""
import json
import sys
import re
from pathlib import Path
from datetime import datetime

# Adiciona paths
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "core"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills"))

# Imports obrigatórios
from core.api_caller import chamar_llm
from skills.kael_executor import executar_acao

# Imports opcionais (com fallback silencioso)
try:
    from skill_watchdog import pode_executar_tarefa_pesada
    from skill_reinforcement import QTable, classificar_tarefa
    AUTONOMIA_OK = True
except Exception:
    AUTONOMIA_OK = False

try:
    from semantic_search import SemanticSearch
    RAG_OK = True
    rag = SemanticSearch()
except Exception:
    RAG_OK = False
    rag = None

MAX_ITERACOES = 12


def notificar_conclusao(titulo: str, mensagem: str):
    """Envia notificação push via am start (Android)."""
    try:
        import subprocess
        subprocess.run(
            ['am', 'start', '-a', 'android.intent.action.VIEW',
             '-d', f'kael://notificacao?titulo={titulo}&msg={mensagem}'],
            timeout=5, capture_output=True
        )
    except Exception:
        pass


def executar(objetivo: str, contexto: str = "") -> dict:
    """Executa tarefa usando loop ReAct com memória RAG."""
    print(f"\n{'='*50}")
    print(f"🤖 KAEL AUTÔNOMO")
    print(f"🎯 Objetivo: {objetivo}")
    print(f"🔄 Máximo de iterações: {MAX_ITERACOES}")
    print(f"{'='*50}\n")

    # Busca contexto relevante no RAG
    contexto_memoria = ""
    if RAG_OK and rag:
        try:
            resultados = rag.buscar(objetivo, top_k=3)
            if resultados:
                contexto_memoria = "📚 Experiências passadas relevantes:\n"
                for doc, score in resultados:
                    if score > 0.1:
                        texto = doc.get("text", "")[:150]
                        contexto_memoria += f"  • {texto}\n"
                print(contexto_memoria)
        except Exception:
            pass

    historico = []

    for i in range(1, MAX_ITERACOES + 1):
        # Verifica recursos antes de chamar LLM
        if AUTONOMIA_OK:
            pode, motivo = pode_executar_tarefa_pesada()
            if not pode:
                print(f"⚠️ [{i}/{MAX_ITERACOES}] Recursos insuficientes: {motivo}")
                return {"success": False, "erro": f"Recursos: {motivo}", "iteracoes": i}

        print(f"\n[{i}/{MAX_ITERACOES}] 🧠 Pensando...")

        # Constrói o prompt
        historico_json = json.dumps(historico[-3:], indent=2, ensure_ascii=False) if historico else "Nenhuma ação ainda"

        prompt = f"""Você é o Kael, um agente autônomo que executa tarefas passo a passo.

**Objetivo:** {objetivo}

**REGRAS DE FIDELIDADE (obrigatórias):**
- Use EXATAMENTE o caminho e o conteúdo pedidos no objetivo. NÃO invente nomes de arquivo nem conteúdo.
- Se o objetivo citar ~/Projetos/..., grave NESSE caminho (expanda ~).
- Para corrigir/atualizar arquivo existente: PRIMEIRO ler_arquivo no caminho pedido, depois escrever_arquivo com a mudança mínima, preservando o restante do código.
- Antes de "finalizado": true, confirme com ler_arquivo ou listar_diretorio que o arquivo pedido existe NO caminho pedido.

{f"Contexto adicional: {contexto}" if contexto else ""}
{contexto_memoria}

**Histórico de ações recentes:**
{historico_json}

**Ferramentas disponíveis:**
- executar_comando(cmd, args): executa comando shell seguro
- escrever_arquivo(caminho, conteudo): cria/edita arquivo
- executar_python(caminho): roda script Python
- listar_diretorio(caminho): lista arquivos
- ler_arquivo(caminho): lê conteúdo de arquivo

**Responda APENAS em JSON válido:**
{{
    "pensamento": "o que vou fazer e por quê",
    "acao": "nome_da_ferramenta",
    "args": {{"param": "valor"}},
    "finalizado": false
}}

Se a tarefa estiver completa, use "finalizado": true e adicione "resultado": "descrição do que foi feito".
"""

        # Chama o LLM
        try:
            resposta = chamar_llm([
                {"role": "system", "content": "Você é o Kael. Responda apenas JSON válido, sem markdown, sem explicações extras."},
                {"role": "user", "content": prompt}
            ], max_tokens=600)

            # Extrai JSON da resposta (lida com markdown)
            resposta_limpa = resposta.strip()
            match = re.search(r'\{[\s\S]*\}', resposta_limpa)
            if match:
                resposta_json = json.loads(match.group())
            else:
                resposta_json = json.loads(resposta_limpa)

            pensamento = resposta_json.get("pensamento", "")
            acao = resposta_json.get("acao", "")
            args = resposta_json.get("args", {})
            finalizado = resposta_json.get("finalizado", False)
            resultado = resposta_json.get("resultado", "")

            print(f"💭 {pensamento[:200]}")

            # Verifica se finalizou
            if finalizado:
                print(f"\n✅ CONCLUÍDO em {i} iterações:")
                print(f"   {resultado[:300]}")

                # Registra aprendizado
                if AUTONOMIA_OK:
                    try:
                        tipo = classificar_tarefa(objetivo)
                        q_table = QTable()
                        q_table.registrar_sucesso(tipo, acao)
                    except Exception:
                        pass

                # Salva no RAG
                if RAG_OK and rag:
                    try:
                        rag.adicionar(
                            f"Tarefa: {objetivo}\nAção: {acao}\nResultado: {resultado[:200]}",
                            metadata={"tipo": "aprendizado", "timestamp": datetime.now().isoformat()}
                        )
                    except Exception:
                        pass

                # Notifica
                notificar_conclusao(
                    "Tarefa Concluída",
                    f"{objetivo[:50]}... em {i} iterações"
                )

                return {"success": True, "resultado": resultado, "iteracoes": i}

            # Executa a ação
            if acao:
                args_str = json.dumps(args, ensure_ascii=False)[:100]
                print(f"🔧 {acao}({args_str})")

                resultado_exec = executar_acao(acao, args)
                resultado_str = json.dumps(resultado_exec, ensure_ascii=False)[:200]
                print(f"✅ Resultado: {resultado_str}")

                historico.append({
                    "iteracao": i,
                    "acao": acao,
                    "args": args,
                    "resultado": resultado_exec
                })
            else:
                print(f"⚠️ Nenhuma ação definida — tentando novamente")
                continue

        except json.JSONDecodeError as e:
            print(f"❌ [{i}] LLM retornou JSON inválido: {e}")
            continue
        except Exception as e:
            print(f"❌ [{i}] Erro: {e}")
            continue

    print(f"\n⚠️ Máximo de iterações atingido ({MAX_ITERACOES})")
    return {"success": False, "erro": "Máximo de iterações", "iteracoes": MAX_ITERACOES, "historico": historico}


if __name__ == "__main__":
    if len(sys.argv) > 1:
        objetivo = " ".join(sys.argv[1:])
    else:
        objetivo = input("🎯 Objetivo: ")

    resultado = executar(objetivo)
    print(f"\n{'='*50}")
    print(json.dumps(resultado, indent=2, ensure_ascii=False))
