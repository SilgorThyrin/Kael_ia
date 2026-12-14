import subprocess
import os
import re

REGISTRO = {
    "nome": "Segurança (GRIM)",
    "versao": "1.1",
    "descricao": "Executa auditoria de segurança local com GRIM.",
    "comandos": ["/scan_seguranca"],
    "autor": "Kael + GRIM"
}
METADATA = REGISTRO

def handler(comando: str, args: list) -> str:
    if not args:
        return "❌ Uso: /scan_seguranca <caminho_da_pasta_ou_arquivo>"
    
    alvo = os.path.expanduser(args[0])
    if not os.path.exists(alvo):
        return f"❌ Caminho não encontrado: {alvo}"

    try:
        cmd = ["grim", "scan", alvo]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        
        if res.returncode != 0:
            cmd = ["python3", "-m", "grim_mcp", "scan", alvo]
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=90)

        output = res.stdout.strip() or res.stderr.strip()
        
        if not output or "Total findings: 0" in output:
            return "✅ Nenhuma vulnerabilidade real encontrada pelo GRIM."
            
        # 1. Extrai o sumário de severidade
        summary_match = re.search(r"Severity:\*?\*?\s*(.*)", output)
        summary = summary_match.group(1) if summary_match else "Desconhecido"

        # 2. Filtra falsos positivos de webshell se for pasta de código
        if "Executable python file in web-served directory" in output:
            return (f"🛡️ **Resultado do GRIM (Código Local)**\n"
                    f"⚠️ O GRIM detectou arquivos `.py` e os classificou como 'webshells'. "
                    f"Isso é um **falso positivo** comum ao escanear o código-fonte do backend.\n\n"
                    f"**Resumo:** {summary}\n"
                    f"Se a pasta `{os.path.basename(alvo)}` não é servida publicamente, ignore este alerta.")

        # 3. Se houver outras vulnerabilidades reais (chaves, senhas, etc), mostra as 3 primeiras
        achados = re.findall(r"## \[(.*?)\] (.*?)\n\n- \*\*ID:\*\* (.*?)\n", output)
        if achados:
            linhas = [f"🛡️ **Relatório GRIM (Top Achados)**\nSeveridade: {summary}\n"]
            for sev, titulo, v_id in achados[:3]:
                linhas.append(f"- **[{sev}]** {titulo.strip()} (ID: `{v_id}`)")
            linhas.append(f"\n*...mais {len(achados)-3} achados ocultos.*")
            return "\n".join(linhas)

        return f"🛡️ **GRIM Concluído:**\n```text\n{output[:1000]}\n```"
        
    except subprocess.TimeoutExpired:
        return "❌ O scan do GRIM excedeu o tempo limite (90s)."
    except FileNotFoundError:
        return "❌ GRIM não encontrado. Verifique se o `pip install grim-mcp` funcionou."
    except Exception as e:
        return f"❌ Erro ao executar GRIM: {e}"
