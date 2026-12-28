"""Modo Explorador v2: detecta inatividade e sugere ações contextuais."""
import json
import os
import subprocess
from pathlib import Path
from datetime import datetime, timedelta

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ATIVIDADE_FILE = DATA_DIR / "ultima_atividade.json"
HISTORICO_SUGESTOES = DATA_DIR / "historico_sugestoes.json"

def registrar_atividade():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ATIVIDADE_FILE.write_text(json.dumps({"timestamp": datetime.now().isoformat()}))

def tempo_desde_ultima_atividade() -> timedelta | None:
    if not ATIVIDADE_FILE.exists():
        return None
    try:
        dados = json.loads(ATIVIDADE_FILE.read_text())
        return datetime.now() - datetime.fromisoformat(dados["timestamp"])
    except Exception:
        return None

def verificar_inatividade(minutos: int = 10) -> bool:
    delta = tempo_desde_ultima_atividade()
    if delta is None:
        return False
    return delta >= timedelta(minutes=minutos)

def _carregar_historico() -> list:
    if HISTORICO_SUGESTOES.exists():
        try:
            return json.loads(HISTORICO_SUGESTOES.read_text())
        except Exception:
            pass
    return []

def _salvar_historico(hist: list):
    HISTORICO_SUGESTOES.parent.mkdir(parents=True, exist_ok=True)
    HISTORICO_SUGESTOES.write_text(json.dumps(hist[-20:], indent=2))

def sugerir_acoes_contextuais() -> list[str]:
    """Gera sugestões baseadas no estado REAL do sistema."""
    sugestoes = []
    
    # 1. Cache LLM
    cache_dir = Path(__file__).resolve().parent.parent / "data" / "cache_llm"
    if cache_dir.exists():
        arquivos = list(cache_dir.glob("*.json"))
        if len(arquivos) > 10:
            sugestoes.append(f"🗑 Limpar cache LLM ({len(arquivos)} arquivos, >5min)")
    
    # 2. Logs antigos
    log_dir = Path(__file__).resolve().parent.parent
    logs = list(log_dir.glob("*.log"))
    logs_grandes = [l for l in logs if l.stat().st_size > 1_000_000]
    if logs_grandes:
        sugestoes.append(f"📄 {len(logs_grandes)} logs grandes (>1MB) para revisar")
    
    # 3. Bateria (via termux-battery-status)
    try:
        r = subprocess.run(["termux-battery-status"], capture_output=True, text=True, timeout=3)
        if r.returncode == 0:
            dados = json.loads(r.stdout)
            pct = dados.get("percentage", 100)
            if pct < 30:
                sugestoes.append(f"🔋 Bateria em {pct}% - ativar modo econômico?")
    except Exception:
        pass
    
    # 4. RAM
    try:
        info = Path("/proc/meminfo").read_text()
        total = int([l for l in info.split("\n") if "MemTotal" in l][0].split()[1])
        available = int([l for l in info.split("\n") if "MemAvailable" in l][0].split()[1])
        pct = round(100 * (total - available) / total, 1)
        if pct > 80:
            sugestoes.append(f"🧠 RAM em {pct}% - fechar apps pesados?")
    except Exception:
        pass
    
    # 5. Aprendizado do Kael
    q_table = Path(__file__).resolve().parent.parent / "data" / "q_table.json"
    if q_table.exists():
        try:
            dados = json.loads(q_table.read_text())
            total = sum(len(v) for v in dados.values())
            if total > 10:
                sugestoes.append(f"🧠 Kael aprendeu {total} abordagens - ver estatísticas?")
        except Exception:
            pass
    
    # 6. Projetos ativos
    projetos = Path.home() / "Projetos"
    if projetos.exists():
        py_files = list(projetos.rglob("*.py"))
        if py_files:
            sugestoes.append(f"📁 {len(py_files)} scripts em ~/Projetos - revisar?")
    
    # 7. Sugestões padrão (sempre disponíveis)
    sugestoes_padrao = [
        "🔄 Atualizar dependências (pip/apt)",
        "📊 Ver dashboard completo",
        "🎮 Mini-jogo: adivinhe o arquivo",
        "🧹 Limpar arquivos temporários",
        "📈 Ver estatísticas de aprendizado"
    ]
    
    # Evita duplicatas com histórico recente
    hist = _carregar_historico()
    recentes = set(hist[-5:])
    for s in sugestoes_padrao:
        if s not in recentes and len(sugestoes) < 8:
            sugestoes.append(s)
    
    # Salva no histórico
    hist.extend(sugestoes[:3])
    _salvar_historico(hist)
    
    return sugestoes[:8]

def mini_jogo_exploracao() -> dict:
    """Mini-jogo: usuário adivinha tamanho de arquivo."""
    import random
    projetos = Path.home() / "Projetos"
    if not projetos.exists():
        return {"erro": "Pasta Projetos não existe"}
    
    arquivos = [f for f in projetos.rglob("*") if f.is_file() and f.stat().st_size > 0][:30]
    if len(arquivos) < 2:
        return {"erro": "Poucos arquivos para o jogo"}
    
    alvo = random.choice(arquivos)
    tamanho = alvo.stat().st_size
    
    opcoes = [tamanho]
    while len(opcoes) < 3:
        fake = random.randint(max(1, tamanho // 2), tamanho * 2)
        if fake not in opcoes:
            opcoes.append(fake)
    random.shuffle(opcoes)
    
    return {
        "pergunta": f"Qual o tamanho do arquivo {alvo.name}?",
        "opcoes": [f"{o} bytes" for o in opcoes],
        "resposta_correta": f"{tamanho} bytes",
        "arquivo": str(alvo)
    }

def estatisticas_aprendizado() -> dict:
    """Retorna estatísticas do QTable."""
    from skill_reinforcement import QTable
    q = QTable()
    return q.estatisticas()

if __name__ == "__main__":
    registrar_atividade()
    print("=== Sugestões Contextuais ===")
    for s in sugerir_acoes_contextuais():
        print(f"  • {s}")
    print("\n=== Mini-jogo ===")
    print(json.dumps(mini_jogo_exploracao(), indent=2, ensure_ascii=False))
    print("\n=== Estatísticas de Aprendizado ===")
    print(json.dumps(estatisticas_aprendizado(), indent=2, ensure_ascii=False))
