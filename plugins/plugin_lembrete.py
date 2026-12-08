"""Plugin de lembretes e alarmes."""
import json
from pathlib import Path
from datetime import datetime, timedelta

REGISTRO = {
    "nome": "Lembretes",
    "versao": "1.0",
    "descricao": "Cria e lista lembretes com horário",
    "comandos": ["/lembrete", "/lembretes", "/alarme"],
    "autor": "Kael"
}

LEMBRETES_FILE = Path(__file__).resolve().parent.parent / "data" / "lembretes.json"

def _carregar() -> list:
    if LEMBRETES_FILE.exists():
        try:
            return json.loads(LEMBRETES_FILE.read_text())
        except Exception:
            pass
    return []

def _salvar(lembretes: list):
    LEMBRETES_FILE.parent.mkdir(parents=True, exist_ok=True)
    LEMBRETES_FILE.write_text(json.dumps(lembretes, indent=2, ensure_ascii=False))

def handler(comando: str, args: list) -> str:
    if not args:
        lembretes = _carregar()
        if not lembretes:
            return "📝 Nenhum lembrete.\nUse: /lembrete <minutos> <texto>\nExemplo: /lembrete 30 tomar café"
        
        agora = datetime.now()
        ativos = [l for l in lembretes if datetime.fromisoformat(l["horario"]) > agora]
        
        if not ativos:
            return "📝 Nenhum lembrete ativo"
        
        lista = "\n".join([
            f"  {i+1}. ⏰ {l['horario'][11:16]} - {l['texto']}"
            for i, l in enumerate(ativos[:10])
        ])
        return f"📝 **Lembretes ativos:**\n{lista}"
    
    # Criar lembrete
    try:
        minutos = int(args[0])
        texto = " ".join(args[1:])
        
        if minutos < 1 or minutos > 1440:
            return "⚠️ Use entre 1 e 1440 minutos (24h)"
        
        if not texto:
            return "⚠️ Inclua o texto do lembrete"
        
        horario = (datetime.now() + timedelta(minutes=minutos)).isoformat()
        
        lembretes = _carregar()
        lembretes.append({
            "texto": texto,
            "horario": horario,
            "criado_em": datetime.now().isoformat(),
            "minutos": minutos
        })
        _salvar(lembretes)
        
        return f"⏰ **Lembrete criado!**\n📝 {texto}\n⏰ Em {minutos} minutos ({horario[11:16]})"
    
    except ValueError:
        return "⚠️ Use: /lembrete <minutos> <texto>\nExemplo: /lembrete 30 tomar café"

if __name__ == "__main__":
    print(handler("/lembrete", ["30", "tomar", "café"]))
