"""Consolidação de Memória (#3.1): agrupa, sumariza, aplica decay e remove duplicatas."""
import json
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional

DB_PATH = Path("data/memoria_vetorial.db")
APRENDIZADO_PATH = Path("data/aprendizado_kael.json")
KAEL_MEMORY_PATH = Path("data/kael_memory.db")


def _hash_texto(texto: str) -> str:
    """Gera hash SHA256 de um texto."""
    return hashlib.sha256(texto.encode()).hexdigest()


def _dias_desde(timestamp_str: str) -> float:
    """Calcula dias desde um timestamp ISO."""
    try:
        dt = datetime.fromisoformat(timestamp_str)
        return (datetime.now() - dt).days
    except Exception:
        return 0


def _fator_decay(dias: int, meia_vida: int = 30) -> float:
    """Calcula fator de decay exponencial (meia-vida = 30 dias)."""
    import math
    return math.exp(-0.693 * dias / meia_vida)  # ln(2) = 0.693


def agrupar_memorias_similares(memorias: List[Dict], threshold: float = 0.7) -> List[List[Dict]]:
    """
    Agrupa memórias similares usando similaridade de texto simples (Jaccard).
    Retorna lista de grupos (cada grupo é uma lista de memórias similares).
    """
    if not memorias:
        return []
    
    grupos = []
    usados = set()
    
    for i, mem1 in enumerate(memorias):
        if i in usados:
            continue
        
        grupo = [mem1]
        usados.add(i)
        texto1 = set(mem1.get("texto", mem1.get("objetivo", "")).lower().split())
        
        for j, mem2 in enumerate(memorias[i+1:], i+1):
            if j in usados:
                continue
            
            texto2 = set(mem2.get("texto", mem2.get("objetivo", "")).lower().split())
            
            # Similaridade Jaccard
            intersecao = len(texto1 & texto2)
            uniao = len(texto1 | texto2)
            similaridade = intersecao / uniao if uniao > 0 else 0
            
            if similaridade >= threshold:
                grupo.append(mem2)
                usados.add(j)
        
        grupos.append(grupo)
    
    return grupos


def sumarizar_grupo(grupo: List[Dict], llm=None) -> str:
    """
    Sumariza um grupo de memórias similares via LLM.
    Retorna texto sumarizado.
    """
    if not grupo:
        return ""
    
    # Se só tem 1 memória, retorna o texto original
    if len(grupo) == 1:
        return grupo[0].get("texto", grupo[0].get("objetivo", ""))
    
    # Monta texto para sumarização
    textos = []
    for i, mem in enumerate(grupo[:5], 1):  # Limita a 5 para economizar tokens
        texto = mem.get("texto", mem.get("objetivo", ""))
        textos.append(f"{i}. {texto}")
    
    texto_combinado = "\n".join(textos)
    
    # Se não tem LLM, retorna combinação simples
    if llm is None:
        return f"[{len(grupo)} memórias similares] {textos[0]}"
    
    try:
        prompt = f"""Sumarize as seguintes memórias similares em um único texto conciso (máx 200 palavras):

{textos}

Responda APENAS com o texto sumarizado, sem introduções."""
        
        resposta = llm(prompt)
        return resposta.strip()
    except Exception:
        return f"[{len(grupo)} memórias similares] {textos[0]}"


def aplicar_decay(memorias: List[Dict], meia_vida: int = 30) -> List[Dict]:
    """
    Aplica decay temporal nas memórias.
    Retorna memórias ordenadas por importância ajustada.
    """
    for mem in memorias:
        timestamp = mem.get("timestamp", mem.get("criado_em", ""))
        dias = _dias_desde(timestamp)
        decay = _fator_decay(dias, meia_vida)
        
        # Ajusta importância/peso
        importancia_original = mem.get("importancia", mem.get("nota", 5))
        mem["importancia_ajustada"] = importancia_original * decay
        mem["dias_desde_criacao"] = dias
        mem["fator_decay"] = round(decay, 3)
    
    # Ordena por importância ajustada (maior primeiro)
    memorias.sort(key=lambda x: x.get("importancia_ajustada", 0), reverse=True)
    return memorias


def remover_duplicatas(memorias: List[Dict]) -> List[Dict]:
    """Remove memórias duplicadas (mesmo hash de texto)."""
    vistas = set()
    unicas = []
    
    for mem in memorias:
        texto = mem.get("texto", mem.get("objetivo", ""))
        hash_texto = _hash_texto(texto)
        
        if hash_texto not in vistas:
            vistas.add(hash_texto)
            unicas.append(mem)
    
    return unicas


def filtrar_baixa_eficacia(memorias: List[Dict], threshold_uso: int = 0, threshold_nota: float = 3.0) -> List[Dict]:
    """
    Filtra memórias de baixa eficácia (pouco uso ou nota baixa).
    Mantém memórias com uso >= threshold_uso OU nota >= threshold_nota.
    """
    filtradas = []
    for mem in memorias:
        uso = mem.get("uso", mem.get("vezes_usada", 0))
        nota = mem.get("nota", mem.get("importancia", 5))
        
        if uso >= threshold_uso or nota >= threshold_nota:
            filtradas.append(mem)
    
    return filtradas


def consolidar_memoria_vetorial(llm=None, meia_vida: int = 30, threshold_agrupamento: float = 0.7) -> Dict:
    """
    Consolida a memória vetorial (SQLite FTS5 + TF-IDF).
    Retorna estatísticas da consolidação.
    """
    from core.memoria_vetorial import get_memoria
    
    memoria = get_memoria()
    todas = memoria.listar(limite=1000)
    
    if not todas:
        return {"sucesso": True, "mensagem": "Nenhuma memória para consolidar", "memorias_processadas": 0}
    
    # 1. Remover duplicatas
    unicas = remover_duplicatas(todas)
    duplicatas_removidas = len(todas) - len(unicas)
    
    # 2. Aplicar decay temporal
    com_decay = aplicar_decay(unicas, meia_vida)
    
    # 3. Filtrar baixa eficácia (nota < 3 e 0 usos)
    filtradas = filtrar_baixa_eficacia(com_decay, threshold_uso=0, threshold_nota=3.0)
    baixa_eficacia_removidas = len(com_decay) - len(filtradas)
    
    # 4. Agrupar similares
    grupos = agrupar_memorias_similares(filtradas, threshold_agrupamento)
    
    # 5. Sumarizar grupos (se tiver LLM)
    consolidadas = []
    grupos_sumarizados = 0
    for grupo in grupos:
        if len(grupo) > 1 and llm:
            texto_sumarizado = sumarizar_grupo(grupo, llm)
            consolidadas.append({
                "texto": texto_sumarizado,
                "metadata": f"consolidado_de_{len(grupo)}_memorias",
                "timestamp": datetime.now().isoformat(),
                "importancia": max(m.get("importancia", 5) for m in grupo)
            })
            grupos_sumarizados += 1
        else:
            consolidadas.extend(grupo)
    
    # 6. Salvar memórias consolidadas (adiciona novas, mantém antigas não processadas)
    adicionadas = 0
    for mem in consolidadas:
        if "metadata" not in mem or "consolidado" not in mem.get("metadata", ""):
            continue  # Só adiciona as sumarizadas
        try:
            memoria.adicionar(mem["texto"], mem.get("metadata", ""))
            adicionadas += 1
        except Exception:
            pass
    
    return {
        "sucesso": True,
        "memorias_processadas": len(todas),
        "duplicatas_removidas": duplicatas_removidas,
        "baixa_eficacia_removidas": baixa_eficacia_removidas,
        "grupos_formados": len(grupos),
        "grupos_sumarizados": grupos_sumarizados,
        "memorias_consolidadas_adicionadas": adicionadas,
        "memorias_finais": len(consolidadas)
    }


def consolidar_memorias_aprendizado(llm=None, meia_vida: int = 30) -> Dict:
    """
    Consolida as memórias de aprendizado (JSON).
    Retorna estatísticas da consolidação.
    """
    if not APRENDIZADO_PATH.exists():
        return {"sucesso": True, "mensagem": "Nenhuma memória de aprendizado encontrada", "memorias_processadas": 0}
    
    try:
        with open(APRENDIZADO_PATH, 'r', encoding='utf-8') as f:
            dados = json.load(f)
        # Normaliza: se for dict, pega values; se for lista de strings, converte
        if isinstance(dados, dict):
            memorias = list(dados.values()) if all(isinstance(v, dict) for v in dados.values()) else [{"texto": str(v)} for v in dados.values()]
        elif isinstance(dados, list):
            memorias = [m if isinstance(m, dict) else {"texto": str(m)} for m in dados]
        else:
            memorias = [{"texto": str(dados)}]
    except Exception:
        return {"sucesso": False, "erro": "Falha ao carregar memórias de aprendizado"}
    
    if not memorias:
        return {"sucesso": True, "mensagem": "Nenhuma memória de aprendizado para consolidar", "memorias_processadas": 0}
    
    # 1. Remover duplicatas (por hash de código)
    vistas = set()
    unicas = []
    for mem in memorias:
        codigo_hash = mem.get("codigo_hash", _hash_texto(mem.get("codigo", "")))
        if codigo_hash not in vistas:
            vistas.add(codigo_hash)
            unicas.append(mem)
    duplicatas_removidas = len(memorias) - len(unicas)
    
    # 2. Aplicar decay temporal
    for mem in unicas:
        timestamp = mem.get("timestamp", mem.get("criado_em", datetime.now().isoformat()))
        dias = _dias_desde(timestamp)
        decay = _fator_decay(dias, meia_vida)
        nota_original = mem.get("nota", 5)
        mem["nota_ajustada"] = nota_original * decay
        mem["dias_desde_criacao"] = dias
    
    # 3. Filtrar baixa eficácia (nota < 5 e 0 usos)
    filtradas = []
    baixa_eficacia_removidas = 0
    for mem in unicas:
        uso = mem.get("uso", mem.get("vezes_usada", 0))
        nota_ajustada = mem.get("nota_ajustada", mem.get("nota", 5))
        
        if uso >= 1 or nota_ajustada >= 5.0:
            filtradas.append(mem)
        else:
            baixa_eficacia_removidas += 1
    
    # 4. Salvar memórias filtradas
    try:
        with open(APRENDIZADO_PATH, 'w', encoding='utf-8') as f:
            json.dump(filtradas, f, ensure_ascii=False, indent=2)
    except Exception as e:
        return {"sucesso": False, "erro": f"Falha ao salvar: {e}"}
    
    return {
        "sucesso": True,
        "memorias_processadas": len(memorias),
        "duplicatas_removidas": duplicatas_removidas,
        "baixa_eficacia_removidas": baixa_eficacia_removidas,
        "memorias_finais": len(filtradas)
    }


def consolidar_tudo(llm=None, meia_vida: int = 30) -> Dict:
    """
    Consolida todos os tipos de memória.
    Retorna estatísticas consolidadas.
    """
    resultados = {
        "sucesso": True,
        "timestamp": datetime.now().isoformat()
    }
    
    # Consolida memória vetorial
    try:
        resultados["memoria_vetorial"] = consolidar_memoria_vetorial(llm, meia_vida)
    except Exception as e:
        resultados["memoria_vetorial"] = {"sucesso": False, "erro": str(e)}
    
    # Consolida memórias de aprendizado
    try:
        resultados["memorias_aprendizado"] = consolidar_memorias_aprendizado(llm, meia_vida)
    except Exception as e:
        resultados["memorias_aprendizado"] = {"sucesso": False, "erro": str(e)}
    
    return resultados
