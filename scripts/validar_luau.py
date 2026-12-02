"""Validador estático pré-envio de scripts Luau para o Ecos de Aethelgard."""
import argparse
import re
import sys
from pathlib import Path


def validar_codigo_luau(codigo: str) -> list[str]:
    avisos = []
    linhas = codigo.splitlines()

    openers = 0
    ends = 0
    for idx, linha in enumerate(linhas, start=1):
        limpa = re.sub(r"--.*$", "", linha).strip()
        if not limpa:
            continue

        for match in re.finditer(r"\b(?:function|if|for|while)\b", limpa):
            kw = match.group(0)
            if kw == "function" and re.search(r"\bfunction\b.*\bend\b", limpa):
                continue
            openers += 1

        if not re.search(r"\b(?:for|while)\b", limpa):
            for _ in re.finditer(r"\bdo\b", limpa):
                if not re.search(r"\bdo\b.*\bend\b", limpa):
                    openers += 1

        ends += len(re.findall(r"\bend\b", limpa))

        if re.search(r"\bwait\s*\(", limpa) and not re.search(r"\btask\.wait\s*\(", limpa):
            avisos.append(f"Linha {idx}: prefira task.wait() em vez de wait() legado.")

        if re.search(r"\btick\s*\(", limpa):
            avisos.append(f"Linha {idx}: prefira os.clock() ou workspace:GetServerTimeNow() em vez de tick() legado.")

        if re.search(r"(?<!task\.)\b(?:spawn|delay)\s*\(", limpa):
            avisos.append(f"Linha {idx}: prefira task.spawn()/task.delay() em vez de spawn()/delay() legado.")

        if re.search(r"Instance\.new\s*\(", limpa) and ".Parent" not in limpa:
            avisos.append(f"Linha {idx}: Instance.new() sem .Parent na mesma linha — confirme atribuição explícita.")

    # Verifica métodos definidos em tabelas nunca declaradas (ex: function Modulo:metodo)
    tabelas_declaradas = set(re.findall(r"\b(?:local\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*\{", codigo))
    for idx, linha in enumerate(linhas, start=1):
        limpa = re.sub(r"--.*$", "", linha).strip()
        m_metodo = re.match(r"^function\s+([A-Za-z_][A-Za-z0-9_]*)\s*[:.]", limpa)
        if m_metodo:
            nome_tab = m_metodo.group(1)
            if nome_tab not in tabelas_declaradas:
                avisos.append(f"Linha {idx}: tabela '{nome_tab}' usada em função sem ser declarada ('local {nome_tab} = {{}}').")

    if openers != ends:
        avisos.append(f"Possível desbalanceamento de blocos: aberturas={openers}, 'end'={ends}.")

    return avisos


def main():
    parser = argparse.ArgumentParser(description="Valida script Luau antes de enviar ao Roblox Studio.")
    parser.add_argument("arquivo", help="Caminho do arquivo .lua ou .luau")
    args = parser.parse_args()

    path = Path(args.arquivo).expanduser()
    if not path.is_file():
        print(f"Arquivo não encontrado: {path}")
        sys.exit(1)

    codigo = path.read_text(encoding="utf-8", errors="replace")
    avisos = validar_codigo_luau(codigo)
    if not avisos:
        print(f"✅ {path.name}: sem alertas básicos de estrutura/APIs.")
    else:
        print(f"⚠️ {path.name} ({len(avisos)} alerta(s)):")
        for a in avisos:
            print(f"  - {a}")


if __name__ == "__main__":
    main()
