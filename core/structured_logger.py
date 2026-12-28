"""Sistema de logs estruturados em JSON para análise."""
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional

LOG_DIR = Path(__file__).resolve().parent.parent / "data" / "logs"

class StructuredLogger:
    def __init__(self, nome: str = "kael"):
        self.logger = logging.getLogger(nome)
        self.logger.setLevel(logging.INFO)
        
        # Cria diretório de logs
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        
        # Handler para arquivo JSON
        arquivo_log = LOG_DIR / f"{nome}_{datetime.now().strftime('%Y%m%d')}.jsonl"
        handler = logging.FileHandler(str(arquivo_log))
        handler.setFormatter(JsonFormatter())
        self.logger.addHandler(handler)
        
        # Handler para console
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
        self.logger.addHandler(console_handler)
    
    def info(self, mensagem: str, **kwargs):
        self.logger.info(mensagem, extra=kwargs)
    
    def error(self, mensagem: str, **kwargs):
        self.logger.error(mensagem, extra=kwargs)
    
    def warning(self, mensagem: str, **kwargs):
        self.logger.warning(mensagem, extra=kwargs)
    
    def debug(self, mensagem: str, **kwargs):
        self.logger.debug(mensagem, extra=kwargs)

class JsonFormatter(logging.Formatter):
    def format(self, record):
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }
        # Adiciona campos extras
        for key, value in record.__dict__.items():
            if key not in ["msg", "args", "levelname", "levelno", "pathname", 
                          "filename", "module", "exc_info", "exc_text", "stack_info",
                          "lineno", "funcName", "created", "msecs", "relativeCreated",
                          "thread", "threadName", "processName", "process", "message"]:
                log_entry[key] = value
        
        return json.dumps(log_entry, ensure_ascii=False)

# Instância global
logger = StructuredLogger("kael")

if __name__ == "__main__":
    logger.info("Sistema iniciado", version="1.0")
    logger.warning("Bateria baixa", nivel=15)
    logger.error("Falha na API", codigo=500)
    print(f"Logs salvos em: {LOG_DIR}")
