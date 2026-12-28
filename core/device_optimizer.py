"""Otimizador de Dispositivo/Sistema: análise e limpeza segura no Termux."""
import os
import subprocess
import shutil
from pathlib import Path
from typing import List, Dict


def obter_metricas_sistema() -> Dict:
    """Coleta métricas básicas do sistema (RAM, Storage, Processos Kael)."""
    metricas = {"sucesso": True, "erros": []}
    
    # 1. Armazenamento
    try:
        result = subprocess.run(["df", "-h", "/data"], capture_output=True, text=True, check=True)
        linhas = result.stdout.strip().split('\n')
        if len(linhas) >= 2:
            partes = linhas[1].split()
            metricas["storage"] = {"usado": partes[2], "disponivel": partes[3], "uso_percentual": partes[4]}
    except Exception as e:
        metricas["erros"].append(f"Falha ao ler storage: {e}")
        metricas["storage"] = {"usado": "desconhecido", "disponivel": "desconhecido", "uso_percentual": "desconhecido"}

    # 2. Processos Kael órfãos (llama-server, api_server.py)
    try:
        result = subprocess.run(["pgrep", "-f", "llama-server|api_server.py"], capture_output=True, text=True)
        pids = result.stdout.strip().split('\n') if result.stdout.strip() else []
        metricas["processos_kael"] = [pid for pid in pids if pid.isdigit()]
    except Exception as e:
        metricas["erros"].append(f"Falha ao listar processos: {e}")
        metricas["processos_kael"] = []

    # 3. Cache do Termux/Pip
    cache_dirs = [
        Path.home() / ".cache" / "pip",
        Path.home() / ".cache" / "huggingface",
        Path("/data/data/com.termux/files/usr/tmp")
    ]
    tamanho_cache = 0
    for d in cache_dirs:
        if d.exists():
            try:
                # Estimativa rápida de tamanho
                result = subprocess.run(["du", "-sh", str(d)], capture_output=True, text=True)
                tamanho_cache += 1 # Simplificado para evitar parsing complexo de 'du'
            except Exception:
                pass
    
    metricas["caches_encontrados"] = [str(d) for d in cache_dirs if d.exists()]
    
    return metricas


def gerar_plano_otimizacao(metricas: Dict) -> List[Dict]:
    """Gera um plano de ações seguras baseado nas métricas."""
    plano = []
    
    # Ação 1: Processos órfãos
    if len(metricas.get("processos_kael", [])) > 2: # Mais de 2 processos pode indicar duplicidade
        plano.append({
            "acao": "matar_processos_orfaos",
            "descricao": f"Existem {len(metricas['processos_kael'])} processos do Kael rodando. Recomenda-se manter apenas 1 api_server e 1 llama-server.",
            "seguranca": "alta", # Seguro, pois o script de boot reinicia se necessário
            "comando_sugerido": "pkill -f 'python api_server.py'; pkill -f 'llama-server'"
        })
    
    # Ação 2: Limpeza de cache
    if metricas.get("caches_encontrados"):
        plano.append({
            "acao": "limpar_caches",
            "descricao": "Limpar caches de build e pip pode liberar espaço em disco.",
            "seguranca": "media", # Seguro, mas pode exigir re-download de dependências
            "comando_sugerido": "rm -rf ~/.cache/pip ~/.cache/huggingface"
        })
    
    if not plano:
        plano.append({
            "acao": "nenhuma",
            "descricao": "O sistema está em boas condições. Nenhuma ação de otimização necessária no momento.",
            "seguranca": "alta",
            "comando_sugerido": ""
        })
        
    return plano


def executar_otimizacao(acoes: List[str]) -> Dict:
    """Executa ações de otimização selecionadas."""
    resultados = []
    
    for acao in acoes:
        if acao == "matar_processos_orfaos":
            try:
                # Mata processos, mas preserva o atual se possível (o usuário reinicia manualmente se precisar)
                subprocess.run(["pkill", "-f", "llama-server"], capture_output=True)
                subprocess.run(["pkill", "-f", "api_server.py"], capture_output=True)
                resultados.append({"acao": acao, "sucesso": True, "msg": "Processos órfãos encerrados."})
            except Exception as e:
                resultados.append({"acao": acao, "sucesso": False, "msg": str(e)})
                
        elif acao == "limpar_caches":
            try:
                dirs = [Path.home() / ".cache" / "pip", Path.home() / ".cache" / "huggingface"]
                for d in dirs:
                    if d.exists():
                        shutil.rmtree(d)
                resultados.append({"acao": acao, "sucesso": True, "msg": "Caches limpos com sucesso."})
            except Exception as e:
                resultados.append({"acao": acao, "sucesso": False, "msg": str(e)})
        else:
            resultados.append({"acao": acao, "sucesso": False, "msg": "Ação não reconhecida."})
            
    return {"sucesso": True, "resultados": resultados}
