# 🗺️ Mapa do Projeto Kael

> Gerado automaticamente em 12/12/2026
> Use este documento para verificação e manutenção do projeto.

---

## 📊 Visão Geral
| Métrica | Valor |
| :--- | :--- |
| Arquivos Python | 2870+ |
| APIs configuradas | 4 (Groq, Gemini, NVIDIA, Fallback) |
| Plugins | 36+ |
| Core modules | 75+ |
| **Novo: Ciclos Autônomos** | **ReAct + Reflexion + Task Planner** |

---

## 🧠 Novos Módulos de Inteligência e Autonomia (`core/`)
| Arquivo | Classes | Descrição |
| :--- | :--- | :--- |
| `reasoning.py` | `ReasoningEngine` | Motor ReAct + Reflexion. Gerencia o banco de lições (`lessons`) no SQLite. |
| `task_planner.py` | `TaskPlanner` | Decompõe objetivos complexos em subtarefas atômicas com fallback seguro. |
| `natural_language_executor.py` | `NaturalLanguageExecutor` | Orquestrador do loop. Consulta lições, monta prompt ReAct e executa. |
| `kael_executor.py` | `executar()` | Dispatcher resiliente de ferramentas (`ler_arquivo`, `escrever_arquivo`). |

*(O restante da estrutura de módulos, skills, plugins e rotas permanece conforme a versão anterior, com a adição do script raiz `kael_autonomo.py`)*

---

## 🔄 Fluxo de Dados Atualizado (Loop Autônomo)
1. **OBJETIVO** → TaskPlanner (decompõe em subtarefas com dependências)
2. **SUBTAREFA** → NaturalLanguageExecutor (consulta lições passadas no SQLite)
3. **REACT PROMPT** → LLM (gera JSON: pensamento, acao, parametros)
4. **DISPATCH** → kael_executor.executar(acao, **parametros)
5. **RESULTADO** → Se "sucesso": avança. Se "falha": ReasoningEngine.save_lesson()
6. **LOOP** → Repete até critério de sucesso ou limite de iterações.

## 2026-12-14: + core/gerador_dinamico.py (v5) e rota POST /gerar_codigo_llm (geracao dinamica cloud-first, validador + anti-eco). Fase 2 item 2 concluido.
