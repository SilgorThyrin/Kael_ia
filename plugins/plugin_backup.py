"""Plugin de backup automático dos projetos."""
import subprocess
import tarfile
from pathlib import Path
from datetime import datetime

REGISTRO = {
    "nome": "Backup",
    "versao": "1.0",
    "descricao": "Backup incremental dos projetos",
    "comandos": ["/backup", "/backup_projetos"],
    "autor": "Kael"
}

BACKUP_DIR = Path.home() / "backups_kael"

def criar_backup(diretorio: Path = None) -> dict:
    """Cria backup compactado do diretório."""
    if diretorio is None:
        diretorio = Path.home() / "Projetos"
    
    if not diretorio.exists():
        return {"sucesso": False, "erro": f"Diretório não existe: {diretorio}"}
    
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    nome_arquivo = f"backup_{diretorio.name}_{timestamp}.tar.gz"
    caminho_backup = BACKUP_DIR / nome_arquivo
    
    try:
        with tarfile.open(str(caminho_backup), "w:gz") as tar:
            tar.add(str(diretorio), arcname=diretorio.name)
        
        tamanho_mb = caminho_backup.stat().st_size / (1024 * 1024)
        return {
            "sucesso": True,
            "arquivo": str(caminho_backup),
            "tamanho_mb": round(tamanho_mb, 2),
            "diretorio": str(diretorio)
        }
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}

def listar_backups() -> list:
    """Lista backups existentes."""
    if not BACKUP_DIR.exists():
        return []
    
    backups = []
    for arquivo in sorted(BACKUP_DIR.glob("backup_*.tar.gz"), reverse=True):
        stat = arquivo.stat()
        backups.append({
            "nome": arquivo.name,
            "tamanho_mb": round(stat.st_size / (1024 * 1024), 2),
            "criado_em": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M")
        })
    
    return backups[:10]  # Últimos 10

def handler(comando: str, args: list) -> str:
    if not args or args[0] == "criar":
        diretorio = Path(args[1]) if len(args) > 1 else None
        resultado = criar_backup(diretorio)
        
        if resultado["sucesso"]:
            return (f"✅ **Backup criado!**\n"
                    f"📁 {resultado['arquivo']}\n"
                    f"📏 {resultado['tamanho_mb']} MB\n"
                    f"📂 {resultado['diretorio']}")
        else:
            return f"❌ Erro: {resultado['erro']}"
    
    elif args[0] == "listar":
        backups = listar_backups()
        if not backups:
            return "📦 Nenhum backup encontrado"
        
        lista = "\n".join([
            f"  {i+1}. {b['nome']} ({b['tamanho_mb']} MB) - {b['criado_em']}"
            for i, b in enumerate(backups)
        ])
        return f"📦 **Últimos backups:**\n{lista}"
    
    else:
        return "⚠️ Uso: /backup [criar|listar] [diretorio]"

if __name__ == "__main__":
    print(handler("/backup", ["criar"]))
