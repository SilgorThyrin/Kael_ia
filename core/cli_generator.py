"""Kael gera CLIs proprios no padrao CLI-Anything: SKILL.md + <nome>.py validados."""
import json, os, py_compile, re, subprocess, sys

from core.gerador_dinamico import gerar_codigo_llm

DIR_BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cli_generated")
INDICE = os.path.join(DIR_BASE, "indice.json")

REGRAS_HARNESS = (
    "CLI Python estilo CLI-Anything: argparse com subcomandos e --help obrigatorio, "
    "flag --json opcional, docstring curta, erros com exit code != 0, "
    "somente stdlib + requests. "
    "PROIBIDO: usar chaves {} para blocos de controle (if/for/while/function). "
    "Permitido: dicts literais como {'key': 'value'}. "
    "Sempre use indentacao 4 espacos para blocos."
)

def _escrever_atomico(caminho, conteudo):
    tmp = caminho + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(conteudo)
    os.replace(tmp, caminho)

def _ler_indice():
    if os.path.exists(INDICE):
        with open(INDICE, encoding="utf-8") as f:
            return json.load(f)
    return []

def _teste_help(py_path, timeout=20):
    try:
        p = subprocess.run([sys.executable, py_path, "--help"],
                           capture_output=True, text=True, timeout=timeout)
        return p.returncode == 0, (p.stdout + p.stderr).strip()[:300]
    except Exception as e:
        return False, str(e)

def gerar_cli(nome, objetivo, software_alvo=""):
    nome = re.sub(r"[^a-z0-9-]", "-", nome.lower()).strip("-") or "cli-sem-nome"
    pedido = (f"Crie um CLI chamado '{nome}'"
              + (f" para o software/servico: {software_alvo}." if software_alvo else ".")
              + f" Objetivo: {objetivo}. Regras: {REGRAS_HARNESS}")
    r = gerar_codigo_llm(pedido, linguagem="python")
    if not r.get("sucesso"):
        return {"sucesso": False, "erro": r.get("erro"), "detalhes": r}
    pasta = os.path.join(DIR_BASE, nome)
    os.makedirs(pasta, exist_ok=True)
    py_path = os.path.join(pasta, nome + ".py")
    _escrever_atomico(py_path, r["codigo"] + "\n")
    try:
        py_compile.compile(py_path, doraise=True)
    except py_compile.PyCompileError as e:
        os.remove(py_path)
        return {"sucesso": False, "erro": f"sintaxe invalida: {e}"}
    ok, saida = _teste_help(py_path)
    if not ok:
        os.remove(py_path)
        return {"sucesso": False, "erro": f"teste --help falhou: {saida}"}
    skill = (f"# {nome}\n\n## Objetivo\n{objetivo}\n\n## Alvo\n{software_alvo or 'nativo (Termux/PC)'}\n\n"
             f"## Uso\npython {nome}.py --help\npython {nome}.py <subcomando> --json\n\n"
             f"## Origem\nGerado pelo Kael via /gerar_codigo_llm (origem: {r.get('origem')})\n")
    _escrever_atomico(os.path.join(pasta, "SKILL.md"), skill)
    indice = [i for i in _ler_indice() if i.get("nome") != nome]
    indice.append({"nome": nome, "software": software_alvo, "objetivo": objetivo,
                   "arquivo": f"{nome}/{nome}.py", "origem": r.get("origem")})
    _escrever_atomico(INDICE, json.dumps(indice, ensure_ascii=False, indent=2))
    return {"sucesso": True, "nome": nome, "pasta": pasta,
            "origem": r.get("origem"), "teste_help": "ok"}
