"""Gerencia testes que precisam do PC com Godot instalado."""
import json
from pathlib import Path

PASTA_TESTES = Path("testes_pendentes")
PASTA_TESTES.mkdir(exist_ok=True)

def registrar_teste_pendente(nome_cli: str, comando_teste: str, descricao: str):
    """Registra teste para executar no PC quando sincronizar."""
    registro = {
        "nome_cli": nome_cli,
        "comando": comando_teste,
        "descricao": descricao,
        "status": "pendente",
        "plataforma_necessaria": "PC com Godot 4"
    }
    
    arquivo = PASTA_TESTES / f"{nome_cli}.json"
    arquivo.write_text(json.dumps(registro, indent=2, ensure_ascii=False))
    print(f"✓ Teste pendente registrado: {arquivo}")

def listar_pendentes():
    """Lista todos os testes pendentes."""
    pendentes = []
    for arquivo in PASTA_TESTES.glob("*.json"):
        dados = json.loads(arquivo.read_text())
        if dados.get("status") == "pendente":
            pendentes.append(dados)
    return pendentes

# Exemplo: registrar teste para kael-scratch
registrar_teste_pendente(
    "kael-scratch",
    "python cli_generated/kael-scratch/kael-scratch.py scratch --json",
    "Verificar se cria arquivo vazio e retorna JSON com status: sucesso"
)

print("Testes pendentes:", listar_pendentes())
