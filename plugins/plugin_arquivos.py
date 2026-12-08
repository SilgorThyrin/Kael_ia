"""Plugin de gerenciamento de arquivos melhorado."""

import os
import shutil
from pathlib import Path

def handler(plugin_nome, comando, args):
    """Gerencia arquivos e diretórios."""
    if not args:
        return "❌ Uso: /arquivo <acao> [args]\nAções: listar, criar, mover, copiar, apagar, info"
    
    acao = args[0].lower()
    
    if acao == 'listar':
        caminho = args[1] if len(args) > 1 else '.'
        try:
            items = sorted(os.listdir(caminho))
            resultado = f"📁 Conteúdo de {caminho}:\n"
            for item in items[:20]:  # Limita a 20
                caminho_completo = os.path.join(caminho, item)
                tipo = '📁' if os.path.isdir(caminho_completo) else '📄'
                resultado += f"  {tipo} {item}\n"
            if len(items) > 20:
                resultado += f"  ... e mais {len(items) - 20} itens"
            return resultado
        except Exception as e:
            return f"❌ Erro: {e}"
    
    elif acao == 'criar':
        if len(args) < 2:
            return "❌ Uso: /arquivo criar <caminho>"
        caminho = args[1]
        try:
            Path(caminho).parent.mkdir(parents=True, exist_ok=True)
            Path(caminho).touch()
            return f"✅ Arquivo criado: {caminho}"
        except Exception as e:
            return f"❌ Erro: {e}"
    
    elif acao == 'info':
        if len(args) < 2:
            return "❌ Uso: /arquivo info <caminho>"
        caminho = args[1]
        try:
            stat = os.stat(caminho)
            tamanho = stat.st_size
            resultado = f"📊 Informações de {caminho}:\n"
            resultado += f"  Tamanho: {tamanho} bytes ({tamanho/1024:.2f} KB)\n"
            resultado += f"  Modificado: {stat.st_mtime}\n"
            resultado += f"  Tipo: {'Diretório' if os.path.isdir(caminho) else 'Arquivo'}"
            return resultado
        except Exception as e:
            return f"❌ Erro: {e}"
    
    elif acao == 'apagar':
        if len(args) < 2:
            return "❌ Uso: /arquivo apagar <caminho>"
        caminho = args[1]
        try:
            if os.path.isdir(caminho):
                shutil.rmtree(caminho)
                return f"✅ Diretório removido: {caminho}"
            else:
                os.remove(caminho)
                return f"✅ Arquivo removido: {caminho}"
        except Exception as e:
            return f"❌ Erro: {e}"
    
    return f"❌ Ação desconhecida: {acao}"

METADATA = {
    'nome': 'Arquivos',
    'descricao': 'Gerenciamento avançado de arquivos',
    'comandos': ['/arquivo', '/file', '/files'],
    'autor': 'Kael'
}
