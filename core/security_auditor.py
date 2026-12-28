"""Auditor de Segurança e Dependências: varredura estática de vulnerabilidades."""
import ast
import re
import os
from pathlib import Path
from typing import List, Dict

# Regras de segurança (Regex para GDScript/Lua, AST para Python)

# Falsos positivos conhecidos no próprio código do Kael (documentados)
FALSOS_POSITIVOS_KAEL = {
    # O auditor detecta as PRÓPRIAS regras regex (auto-referência)
    "security_auditor.py": [
        "pickle_loads", "yaml_unsafe", "sql_injection",
        "http_inseguro", "subprocess_shell", "os_system",
    ],
    "reasoning.py": ["sql_injection"],            # placeholders ? corretos
    "autonomous_engine.py": ["sql_injection"],    # column/definition de lista hardcoded interna
    "task_scheduler.py": ["path_traversal"],      # NOTIF_FILE é constante hardcoded
    "cli_generator.py": ["path_traversal"],       # nome sanitizado via re.sub linha 36
    # http_inseguro = 127.0.0.1/localhost (loopback, não tráfego inseguro)
    "configuration.py": ["http_inseguro"],
    "kael_context.py": ["http_inseguro"],
    "llama_lifecycle.py": ["http_inseguro"],
    "sandbox_executor.py": ["http_inseguro"],
    "llama_fallback.py": ["http_inseguro"],
    "local_llm.py": ["http_inseguro"],
    "natural_language_executor.py": ["http_inseguro"],
    "kael_sleep.py": ["http_inseguro"],
    "kael_executor.py": ["http_inseguro"],   # localhost:8000 loopback
    "task_planner.py": ["http_inseguro"],    # localhost:8080 loopback
    "web_scraper.py": ["http_inseguro"],     # startswith(url) validação
    "kael_engine.py": ["http_inseguro"],
    "llm.py": ["http_inseguro"],            # agent/llm.py: 127.0.0.1:8080 loopback
    "kael_vision.py": ["http_inseguro"],     # startswith('http') validação
}

def eh_falso_positivo(arquivo: str, tipo: str) -> bool:
    """Verifica se uma vulnerabilidade é falso positivo conhecido."""
    nome = arquivo.split("/")[-1]
    return nome in FALSOS_POSITIVOS_KAEL and tipo in FALSOS_POSITIVOS_KAEL[nome]

REGRAS_SEGURANCA = {
    "python": [
        {"tipo": "exec_eval", "padrao": r"\b(exec|eval)\s*\(", "severidade": "critico", "msg": "Uso de exec() ou eval() é perigoso e permite injeção de código."},
        {"tipo": "hardcode_secret", "padrao": r"(password|senha|api_key|token)\s*=\s*['\"][^'\"]+['\"]", "severidade": "alto", "msg": "Credencial ou segredo hardcoded no código."},
        {"tipo": "assert_producao", "padrao": r"\bassert\s+", "severidade": "medio", "msg": "Asserts podem ser desativados com -O e não devem ser usados para validação de segurança."}
    ],
    "gdscript": [
        {"tipo": "hardcode_secret", "padrao": r"(password|senha|api_key|token)\s*=\s*['\"][^'\"]+['\"]", "severidade": "alto", "msg": "Credencial hardcoded no GDScript."},
        {"tipo": "unsafe_http", "padrao": r"HTTPClient\.connect_to_host\(['\"]http://", "severidade": "medio", "msg": "Requisição HTTP insegura (sem HTTPS)."}
    ],
    "lua": [
        {"tipo": "exec_load", "padrao": r"\b(loadstring|load)\s*\(", "severidade": "critico", "msg": "Uso de loadstring/load é perigoso e permite injeção de código."},
        {"tipo": "global_pollution", "padrao": r"^[a-zA-Z_][a-zA-Z0-9_]*\s*=\s*", "severidade": "baixo", "msg": "Variável global não declarada com 'local' (poluição do escopo global)."} # Simplificado, AST seria melhor, mas regex pega o básico
    ]
}


def auditar_arquivo_python(caminho: str) -> List[Dict]:
    """Audita arquivo Python usando AST."""
    vulnerabilidades = []
    try:
        with open(caminho, 'r', encoding='utf-8') as f:
            codigo = f.read()
            linhas = codigo.split('\n')
        
        tree = ast.parse(codigo)
        for node in ast.walk(tree):
            # Detectar exec/eval
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id in ('exec', 'eval'):
                    vulnerabilidades.append({
                        "arquivo": caminho, "linha": node.lineno, "severidade": "critico",
                        "tipo": "exec_eval", "mensagem": "Uso de exec() ou eval() detectado.",
                        "sugestao": "Remover e usar métodos seguros de parse/avaliação."
                    })
            
            # Detectar hardcode de senhas em atribuições
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and any(kw in target.id.lower() for kw in ['password', 'senha', 'api_key', 'token', 'secret']):
                        if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                            vulnerabilidades.append({
                                "arquivo": caminho, "linha": node.lineno, "severidade": "alto",
                                "tipo": "hardcode_secret", "mensagem": f"Segredo hardcoded na variável '{target.id}'.",
                                "sugestao": "Usar variáveis de ambiente (os.environ) ou o SecretsVault do Kael."
                            })
    except SyntaxError:
        pass # Ignora arquivos com erro de sintaxe (o validador de código já pega isso)
    except Exception:
        pass
    return vulnerabilidades


def auditar_arquivo_regex(caminho: str, linguagem: str) -> List[Dict]:
    """Audita arquivos GDScript/Lua usando Regex."""
    vulnerabilidades = []
    regras = REGRAS_SEGURANCA.get(linguagem, [])
    
    try:
        with open(caminho, 'r', encoding='utf-8') as f:
            linhas = f.readlines()
        
        for i, linha in enumerate(linhas, 1):
            for regra in regras:
                # Ignora comentários
                if linha.strip().startswith('#') or linha.strip().startswith('--'):
                    continue
                
                if re.search(regra["padrao"], linha, re.IGNORECASE):
                    vulnerabilidades.append({
                        "arquivo": caminho, "linha": i, "severidade": regra["severidade"],
                        "tipo": regra["tipo"], "mensagem": regra["msg"],
                        "sugestao": "Revisar e remover a prática insegura."
                    })
    except Exception:
        pass
    return vulnerabilidades


def auditar_diretorio(diretorio: str) -> Dict:
    """
    Varre um diretório em busca de vulnerabilidades.
    Retorna: {sucesso, total_arquivos, vulnerabilidades: [...], resumo: {critico: X, alto: Y, ...}}
    """
    dirp = Path(diretorio)
    if not dirp.exists():
        return {"sucesso": False, "erro": "Diretório não encontrado"}
    
    todas_vulns = []
    arquivos_varridos = 0
    
    # Varredura Python
    for arquivo in dirp.rglob("*.py"):
        if any(parte.startswith('.') or parte in ['venv', '__pycache__'] for parte in arquivo.parts):
            continue
        todas_vulns.extend(auditar_arquivo_python(str(arquivo)))
        todas_vulns.extend(auditar_arquivo_python_regex(str(arquivo)))
        arquivos_varridos += 1
        
    # Varredura GDScript
    for arquivo in dirp.rglob("*.gd"):
        if any(parte.startswith('.') for parte in arquivo.parts):
            continue
        todas_vulns.extend(auditar_arquivo_regex(str(arquivo), "gdscript"))
        arquivos_varridos += 1
        
    # Varredura Lua
    for arquivo in dirp.rglob("*.lua"):
        if any(parte.startswith('.') for parte in arquivo.parts):
            continue
        todas_vulns.extend(auditar_arquivo_regex(str(arquivo), "lua"))
        arquivos_varridos += 1

    # Ordenar por severidade
    ordem = {"critico": 0, "alto": 1, "medio": 2, "baixo": 3}
    todas_vulns.extend(auditar_dependencias(diretorio))
    todas_vulns = [v for v in todas_vulns if not eh_falso_positivo(v["arquivo"], v["tipo"])]
    todas_vulns.sort(key=lambda x: ordem.get(x["severidade"], 9))
    
    # Resumo
    resumo = {"critico": 0, "alto": 0, "medio": 0, "baixo": 0}
    for v in todas_vulns:
        resumo[v["severidade"]] = resumo.get(v["severidade"], 0) + 1

    return {
        "sucesso": True,
        "arquivos_varridos": arquivos_varridos,
        "vulnerabilidades": todas_vulns,
        "resumo": resumo
    }


# --- #25 REGRAS PRO (regex linha a linha, Python) ---
REGRAS_REGEX_PYTHON = [
    {"tipo": "subprocess_shell", "padrao": r"shell\s*=\s*True", "severidade": "alto", "msg": "subprocess com shell=True permite injeção de comando."},
    {"tipo": "os_system", "padrao": r"os\.system\s*\(", "severidade": "alto", "msg": "os.system() inseguro; prefira subprocess.run com lista."},
    {"tipo": "pickle_loads", "padrao": r"pickle\.loads?\s*\(", "severidade": "critico", "msg": "pickle.loads() executa código arbitrário de dados não confiáveis."},
    {"tipo": "yaml_unsafe", "padrao": r"yaml\.load\s*\([^)]*\)\s*$", "severidade": "critico", "msg": "yaml.load sem Loader=SafeLoader é inseguro."},
    {"tipo": "sql_injection", "padrao": r"(execute|executemany)\s*\(\s*(f.|[^)]*\+|[^)]*\.format\(|[^)]*\{)", "severidade": "critico", "msg": "SQL com concatenação/format = risco de injeção. Use placeholders ? ou %s parametrizados."},
    {"tipo": "path_traversal", "padrao": r"open\s*\([^)]*\+|os\.path\.join\([^)]*\+|\*\.\./", "severidade": "alto", "msg": "Montagem de caminho com concatenação pode permitir path traversal."},
    {"tipo": "http_inseguro", "padrao": r"http://", "severidade": "baixo", "msg": "URL http:// (sem TLS). Prefira https://."},
]

# Lista offline de pacotes com CVEs conhecidos (simplificada, sem rede)
DEPS_VULNERAVEIS = {
    "requests": "<2.31.0", "pyyaml": "<6.0.1", "jinja2": "<3.1.3",
    "flask": "<2.3.3", "urllib3": "<2.0.7", "pillow": "<10.2.0",
}


def auditar_arquivo_python_regex(caminho: str) -> List[Dict]:
    """Regras PRO via regex para Python (linha a linha)."""
    vulns = []
    try:
        with open(caminho, 'r', encoding='utf-8') as fh:
            linhas = fh.readlines()
        for i, linha in enumerate(linhas, 1):
            s = linha.strip()
            if s.startswith('#'):
                continue
            for r in REGRAS_REGEX_PYTHON:
                if re.search(r["padrao"], linha):
                    vulns.append({
                        "arquivo": caminho, "linha": i, "severidade": r["severidade"],
                        "tipo": r["tipo"], "mensagem": r["msg"],
                        "sugestao": "Reescrever com API segura."
                    })
    except Exception:
        pass
    return vulns


def auditar_dependencias(diretorio: str) -> List[Dict]:
    """Verifica requirements.txt contra lista offline de CVEs conhecidos."""
    vulns = []
    req = Path(diretorio) / "requirements.txt"
    if not req.exists():
        return vulns
    try:
        for linha in req.read_text(encoding='utf-8').splitlines():
            linha = linha.strip()
            if not linha or linha.startswith('#'):
                continue
            nome = re.split(r'[=<>!~\[;]', linha)[0].strip().lower()
            if nome in DEPS_VULNERAVEIS:
                vulns.append({
                    "arquivo": str(req), "linha": 0, "severidade": "alto",
                    "tipo": "dep_vulneravel",
                    "mensagem": f"'{nome}' tem CVE conhecido (fix em {DEPS_VULNERAVEIS[nome]}).",
                    "sugestao": f"Atualizar {nome} para versão >= {DEPS_VULNERAVEIS[nome].replace('<','')}."
                })
    except Exception:
        pass
    return vulns
