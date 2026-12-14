from pathlib import Path

arquivo = Path("api_server.py")
texto = arquivo.read_text(encoding="utf-8")

# Substituir o import e a chamada no endpoint /gerar_cli
texto_antigo = """from core.gerador_dinamico import gerar_codigo_llm

        resultado = gerar_codigo_llm(
            objetivo=objetivo,
            linguagem=linguagem
        )"""

texto_novo = """from core.cli_generator import gerar_cli as gerar_cli_completo

        resultado = gerar_cli_completo(
            nome=data.get('nome', 'kael-cli'),
            objetivo=objetivo,
            software_alvo=data.get('software_alvo', '')
        )"""

if texto_antigo in texto:
    texto = texto.replace(texto_antigo, texto_novo)
    arquivo.write_text(texto, encoding="utf-8")
    print("✅ Endpoint corrigido para usar cli_generator.gerar_cli()")
else:
    print("⚠️ Texto antigo nao encontrado. Verifique manualmente.")
