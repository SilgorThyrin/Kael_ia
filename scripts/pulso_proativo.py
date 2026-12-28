"""Monitoramento proativo em segundo plano (Daemon Thread) sem acordar o LLM."""
from __future__ import annotations
import os
import time
import hashlib
import subprocess
import threading
import logging
from pathlib import Path
from typing import Optional

# Configuração do logger específico para este módulo
logger = logging.getLogger("PulsoProativo")
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

BASE_DIR = Path(__file__).resolve().parent.parent
FILA_PC = BASE_DIR / "data" / "fila_pc.json"
PROJETO_AETHELGARD = Path.home() / "Projetos" / "Ecos_de_Aethelgard" / "src"

class PulsoProativo:
    def __init__(self, intervalo_minutos: int = 30):
        self.intervalo = intervalo_minutos * 60
        self._hash_fila_anterior: Optional[str] = None
        self._hash_projeto_anterior: Optional[str] = None
        self._rodando = False
        self._thread: Optional[threading.Thread] = None

    def _calcular_hash_arquivo(self, caminho: Path) -> str:
        if not caminho.exists():
            logger.debug(f"Arquivo não encontrado: {caminho}")
            return "vazio"
        try:
            return hashlib.md5(caminho.read_bytes()).hexdigest()
        except PermissionError as e:
            logger.error(f"Permissão negada ao ler {caminho}: {e}")
            return "erro"
        except Exception as e:
            logger.error(f"Erro inesperado ao calcular hash de {caminho}: {e}")
            return "erro"

    def _calcular_hash_diretorio(self, diretorio: Path) -> str:
        if not diretorio.exists() or not diretorio.is_dir():
            logger.debug(f"Diretório não encontrado ou inválido: {diretorio}")
            return "vazio"
        try:
            # Hash simples baseado nos nomes e datas de modificação dos arquivos .lua
            arquivos = sorted(diretorio.rglob("*.lua"))
            info = "".join(f"{f.name}:{f.stat().st_mtime}" for f in arquivos)
            return hashlib.md5(info.encode('utf-8')).hexdigest()
        except PermissionError as e:
            logger.error(f"Permissão negada ao escanear {diretorio}: {e}")
            return "erro"
        except Exception as e:
            logger.error(f"Erro inesperado ao calcular hash do diretório {diretorio}: {e}")
            return "erro"

    def _notificar(self, titulo: str, mensagem: str):
        """Dispara notificação nativa do Termux."""
        try:
            subprocess.run([
                "termux-notification",
                "--title", titulo,
                "--content", mensagem,
                "--priority", "default",
                "--led-color", "00FF00"  # Verde para indicar status OK/Proativo
            ], check=False, timeout=10)
            logger.info(f"Notificação enviada: {titulo}")
        except FileNotFoundError:
            logger.warning("termux-notification não encontrado. Verifique se o pacote está instalado.")
        except subprocess.TimeoutExpired:
            logger.error("Timeout ao enviar notificação termux-notification.")
        except Exception as e:
            logger.error(f"Falha ao enviar notificação: {e}")

    def _loop_de_vigilancia(self):
        """Loop principal que roda em background."""
        # Inicializa o estado atual na primeira execução
        self._hash_fila_anterior = self._calcular_hash_arquivo(FILA_PC)
        self._hash_projeto_anterior = self._calcular_hash_diretorio(PROJETO_AETHELGARD)
        
        print(f"[Pulso Proativo] Iniciado. Monitorando a cada {self.intervalo // 60} minutos.")

        while self._rodando:
            time.sleep(self.intervalo)
            if not self._rodando:
                break

            # 1. Verificar Fila do PC
            hash_fila_atual = self._calcular_hash_arquivo(FILA_PC)
            if hash_fila_atual != "vazio" and hash_fila_atual != self._hash_fila_anterior:
                self._notificar(
                    "🔔 Kael: Ação Pendente no PC",
                    "Detectei novos comandos na fila de sincronização para o Windows."
                )
                self._hash_fila_anterior = hash_fila_atual

            # 2. Verificar Mudanças no Projeto Roblox
            hash_projeto_atual = self._calcular_hash_diretorio(PROJETO_AETHELGARD)
            if hash_projeto_atual != "vazio" and hash_projeto_atual != self._hash_projeto_anterior:
                self._notificar(
                    "🛠️ Kael: Mudança no Projeto",
                    "Detectei alterações na pasta src/ de Ecos de Aethelgard."
                )
                self._hash_projeto_anterior = hash_projeto_atual

    def iniciar(self):
        if not self._rodando:
            self._rodando = True
            self._thread = threading.Thread(target=self._loop_de_vigilancia, daemon=True)
            self._thread.start()

    def parar(self):
        self._rodando = False

# Instância global para ser chamada pelo api_server
monitor = PulsoProativo(intervalo_minutos=30)
