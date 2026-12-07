"""Modo Explorador: detecta inatividade e sugere ações úteis."""
import json
from pathlib import Path
from datetime import datetime, timedelta

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ATIVIDADE_FILE = DATA_DIR / "ultima_atividade.json"

def registrar_atividade():
    """Registra timestamp da última atividade do usuário."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ATIVIDADE_FILE.write_text(json.dumps({
        "timestamp": datetime.now().isoformat()
    }))

def tempo_desde_ultima_atividade() -> timedelta | None:
    """Retorna tempo desde a última atividade."""
    if not ATIVIDADE_FILE.exists():
        return None
    try:
        dados = json.loads(ATIVIDADE_FILE.read_text())
        ultima = datetime.fromisoformat(dados["timestamp"])
        return datetime.now() - ultima
    except Exception:
        return None

def verificar_inatividade(minutos: int = 10) -> bool:
    """Verifica se usuário está inativo há X minutos."""
    delta = tempo_desde_ultima_atividade()
    if delta is None:
        return False
    return delta >= timedelta(minutes=minutos)

def sugerir_acoes() -> list[str]:
    """Gera sugestões baseadas no estado do sistema."""
    sugestoes = []
    
    # Verifica cache
    cache_dir = Path(__file__).resolve().parent.parent / "data" / "cache_llm"
    if cache_dir.exists():
        arquivos = list(cache_dir.glob("*.json"))
        if len(arquivos) > 50:
            sugestoes.append(f"🗑 Limpar cache LLM ({len(arquivos)} arquivos)")
    
    # Verifica logs antigos
    log_dir = Path(__file__).resolve().parent.parent
    logs = list(log_dir.glob("*.log"))
    if logs:
        sugestoes.append(f"📄 Verificar logs ({len(logs)} arquivos)")
    
    # Sugestões gerais
    sugestoes.extend([
        "🔄 Atualizar dependências (pip/apt)",
        "📊 Ver status do sistema",
        "🎮 Mini-jogo: adivinhe o arquivo misterioso",
        "🧹 Limpar arquivos temporários"
    ])
    
    return sugestoes[:5]

def mini_jogo_exploracao() -> dict:
    """Mini-jogo: usuário adivinha qual arquivo tem X bytes."""
    import random
    projetos = Path.home() / "Projetos"
    if not projetos.exists():
        return {"erro": "Pasta Projetos não existe"}
    
    arquivos = [f for f in projetos.rglob("*") if f.is_file()][:20]
    if len(arquivos) < 2:
        return {"erro": "Poucos arquivos para o jogo"}
    
    alvo = random.choice(arquivos)
    tamanho = alvo.stat().st_size
    
    # Gera 3 opções (1 correta + 2 aleatórias)
    opcoes = [tamanho]
    while len(opcoes) < 3:
        fake = random.randint(tamanho // 2, tamanho * 2)
        if fake not in opcoes:
            opcoes.append(fake)
    random.shuffle(opcoes)
    
    return {
        "pergunta": f"Qual o tamanho do arquivo {alvo.name}?",
        "opcoes": [f"{o} bytes" for o in opcoes],
        "resposta_correta": f"{tamanho} bytes",
        "arquivo": str(alvo)
    }

if __name__ == "__main__":
    registrar_atividade()
    print("Atividade registrada")
    print("Inativo há:", tempo_desde_ultima_atividade())
    print("Sugestões:", sugerir_acoes())
    print("\nMini-jogo:")
    print(json.dumps(mini_jogo_exploracao(), indent=2))
