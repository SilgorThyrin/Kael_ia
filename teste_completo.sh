#!/bin/bash
set -e
API=http://127.0.0.1:8000

echo "========================================================="
echo "TESTE INTEGRADO DO KAEL — $(date)"
echo "========================================================="

echo ""
echo "[1/6] MEMÓRIA VETORIAL: adicionar + buscar"
curl -s -X POST $API/memoria/adicionar \
  -H 'Content-Type: application/json' \
  -d '{"texto":"O Kael usa Groq como provedor primario de LLM com fallback para Gemini e NVIDIA","metadata":"arquitetura"}' | python3 -m json.tool
echo "--- buscar 'provedor de linguagem' ---"
curl -s -X POST $API/memoria/buscar \
  -H 'Content-Type: application/json' \
  -d '{"query":"provedor de linguagem","top_k":2}' | python3 -m json.tool

echo ""
echo "[2/6] RAG POR CHUNKS: buscar 'Montar' no projeto"
curl -s -X POST $API/rag/buscar \
  -H 'Content-Type: application/json' \
  -d '{"query":"Montar","top_k":2}' | python3 -c '
import sys,json
r=json.load(sys.stdin)
print(f"sucesso: {r[\"sucesso\"]}, encontrados: {len(r[\"resultados\"])}")
for c in r["resultados"]:
    print(f"  {c[\"caminho\"].split(\"/\")[-1]}:{c[\"inicio\"]}-{c[\"fim\"]} {c[\"simbolo\"]}")'

echo ""
echo "[3/6] SKILLS DINÂMICAS: ensinar + listar"
curl -s -X POST $API/skill/ensinar \
  -H 'Content-Type: application/json' \
  -d '{"nome":"Estilo Resposta Kael","palavras_chave":"resposta, explicacao, teste","instrucoes":"Responda em no maximo 3 linhas, direto ao ponto, sem formalidade."}' | python3 -m json.tool
echo "--- listar ---"
curl -s $API/skill/listar | python3 -m json.tool

echo ""
echo "[4/6] CHAT COM COMPRESSÃO + SKILL INJETADA"
echo "(pergunta longa para forçar histórico e ativar skill)"
curl -s -X POST $API/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"Me de uma explicacao curta sobre o que é o Kael"}' | python3 -c '
import sys,json
r=json.load(sys.stdin)
resp=r.get("reply") or r.get("response") or r
print(f"plugin: {r.get(\"plugin\",\"—\")}")
print(f"resposta (primeiros 300 chars):")
print(str(resp)[:300])'

echo ""
echo "[5/6] CORREÇÃO AUTÔNOMA: criar arquivo com bug + corrigir"
mkdir -p ~/teste_kael
cat > ~/teste_kael/mult.py << PY
def mult(a, b):
    return a + b  # BUG: deveria ser *
PY
echo "antes: $(cat ~/teste_kael/mult.py | grep return)"
curl -s -X POST $API/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"/corrigir_visual ~/teste_kael/mult.py a funcao mult esta somando em vez de multiplicar"}' | python3 -m json.tool
echo "depois: $(cat ~/teste_kael/mult.py | grep return)"

echo ""
echo "[6/6] AVALIAÇÃO DE QUALIDADE: gerar código Python"
curl -s -X POST $API/gerar_codigo \
  -H 'Content-Type: application/json' \
  -d '{"objetivo":"funcao que conta quantas vogais tem numa string","linguagem":"python"}' | python3 -c '
import sys,json
r=json.load(sys.stdin)
if r.get("sucesso"):
    print(f"tentativas: {r.get(\"tentativas\",\"?\")}")
    q=r.get("avaliacao_qualidade") or {}
    print(f"nota: {q.get(\"nota\",\"?\")}/10 — {q.get(\"justificativa\",\"\")[:200]}")
    print("codigo (primeiras 5 linhas):")
    print("\n".join(r["codigo"].split("\n")[:5]))
else:
    print("falhou:", r.get("erro"))'

echo ""
echo "========================================================="
echo "TESTE INTEGRADO CONCLUÍDO"
echo "========================================================="
