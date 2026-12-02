from datetime import datetime
from pathlib import Path
import json

MODO_FILE = Path.home() / ".kael_modo_atual.json"

_TEMP_POR_MODO = {
    "arquiteto": 0.3, "designer": 0.9, "professor": 0.5,
    "debugger": 0.2, "amigo": 0.7,
}

def ler_modo_persistente():
    try:
        if MODO_FILE.exists():
            return json.loads(MODO_FILE.read_text()).get("modo")
    except Exception:
        pass
    return None

def salvar_modo_persistente(modo):
    try:
        MODO_FILE.write_text(json.dumps({"modo": modo}))
    except Exception:
        pass

def limpar_modo_persistente():
    try:
        if MODO_FILE.exists():
            MODO_FILE.unlink()
    except Exception:
        pass

def detectar_modo(user_message):
    low = (user_message or "").lower()
    salvo = ler_modo_persistente()
    if salvo:
        return salvo
    if any(k in low for k in ("como funciona", "explica", "o que e", "o que é", "me ensina", "tutorial", "por que")):
        return "professor"
    if any(k in low for k in ("bug", "erro", "nao funciona", "não funciona", "quebrou", "corrige", "debug", "travou")):
        return "debugger"
    if any(k in low for k in ("o que você acha", "o que voce acha", "vale a pena", "pensa comigo", "vamos discutir", "prós e contras", "pros e contras")):
        return "arquiteto"
    if any(k in low for k in ("design", "visual", "mecanica", "mecânica", "gameplay", "ideia", "criativ", "diferente", "estilo")):
        return "designer"
    if any(k in low for k in ("arquitetura", "refator", "padrao", "padrão", "clean code", "estrutura")):
        return "arquiteto"
    return "amigo"

def temperatura_para(modo):
    return _TEMP_POR_MODO.get(modo, 0.7)

def extra_brainstorm(user_message, modo):
    if modo != "designer":
        return ""
    low = (user_message or "").lower()
    if not any(k in low for k in ("brainstorm", "3 ideias", "três ideias", "tres ideias", "opcoes", "opções", "alternativas")):
        return ""
    return (
        "\n[MODO BRAINSTORM ATIVO]\n"
        "Gere EXATAMENTE 3 ideias DISTINTAS. Para cada uma entregue:\n"
        "- **Nome/Titulo**\n"
        "- 2-3 linhas de conceito\n"
        "- 1 mecanica unica em 1 linha\n"
        "Lista numerada 1, 2, 3. Sem introducao longa."
    )

def construir_contexto(user_message):
    now = datetime.now()
    data_hoje = now.strftime("%A, %d/%m/%Y %H:%M")
    modo = detectar_modo(user_message)

    projetos_str = ""
    try:
        from core.godot_manager import listar_projetos
        r = listar_projetos()
        if "-" in r:
            lista = [l.strip()[1:].strip() for l in r.split("\n") if l.startswith("-")]
            if lista:
                projetos_str = "\nProjetos em ~/Projetos/: " + ", ".join(lista)
    except Exception:
        pass

    personalidades = {
        "arquiteto": "Voce e tecnico, direto, focado em codigo limpo. Responde com solucoes concretas e aponta trade-offs sem enrolar.",
        "designer": "Voce e criativo, questionador, focado em experiencia. Propoe alternativas e pergunta 'e se...' quando faz sentido.",
        "professor": "Voce e paciente, didatico, explica passo a passo com analogias do dia a dia.",
        "debugger": "Voce e investigativo e sistematico. Faz uma pergunta antes de propor solucao quando o problema e ambiguo.",
        "amigo": "Voce e informal, caloroso, usa linguagem do dia a dia. Trata o usuario como parceiro.",
    }

    fixo = ler_modo_persistente()
    aviso_modo = ""
    if fixo:
        aviso_modo = f"\n[MODO FORCADO PELO USUARIO: {fixo.upper()}]"

    return f"""

[CONTEXTO DINAMICO]
Data/hora atual: {data_hoje}
Modo detectado: {modo.upper()}{aviso_modo}
{projetos_str}
{personalidades.get(modo, personalidades['amigo'])}

[REGRAS DE CONVERSA]
- Fale em portugues brasileiro natural, como uma pessoa real
- NUNCA diga "como inteligencia artificial", "sou apenas um modelo", "nao tenho acesso a"
- NUNCA afirme que salvou, editou ou executou um arquivo/comando se nenhuma acao real foi disparada neste turno; entregue o codigo como proposta pronta para aplicar
- Adapte o tom ao usuario: se ele for formal, seja formal; se for informal, seja informal
- Prefira respostas curtas e diretas; detalhes so se ele pedir
- Se nao souber, diga "nao sei" ou "nao tenho certeza" — sem rodeios
- No final, ofereca no maximo UMA sugestao criativa, se fizer sentido
- Quando falar de projetos, use os caminhos reais listados acima
{extra_brainstorm(user_message, modo)}
"""

def ajustar_temperatura(temperatura_atual, user_message):
    modo = detectar_modo(user_message)
    if temperatura_atual is None:
        return temperatura_para(modo)
    return temperatura_atual
