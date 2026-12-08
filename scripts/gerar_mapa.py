"""Gera mapa completo do projeto Kael em Markdown."""
import ast
import json
import os
from pathlib import Path
from datetime import datetime

BASE = Path(__file__).resolve().parent.parent
OUTPUT = BASE / "docs" / "MAPA_KAEL.md"

def extrair_info_python(arquivo: Path) -> dict:
    """Extrai classes, funções e docstrings de um arquivo Python."""
    info = {"classes": [], "funcoes": [], "imports": [], "docstring": ""}
    try:
        tree = ast.parse(arquivo.read_text(encoding="utf-8"))
        # Docstring do módulo
        if tree.body and isinstance(tree.body[0], ast.Expr) and isinstance(tree.body[0].value, ast.Constant):
            info["docstring"] = str(tree.body[0].value.value)[:200]
        
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                metodos = [n.name for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
                doc = ast.get_docstring(node) or ""
                info["classes"].append({"nome": node.name, "metodos": metodos, "doc": doc[:150]})
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                # Só funções de topo (não métodos)
                if isinstance(node.parent if hasattr(node, 'parent') else None, ast.Module):
                    doc = ast.get_docstring(node) or ""
                    args = [a.arg for a in node.args.args if a.arg != 'self']
                    info["funcoes"].append({"nome": node.name, "args": args, "doc": doc[:150]})
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    info["imports"].append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    info["imports"].append(f"{node.module} ({', '.join(a.name for a in node.names)})")
    except Exception as e:
        info["erro"] = str(e)
    return info

def listar_arquivos(diretorio: Path, extensoes: list[str]) -> list[Path]:
    """Lista arquivos recursivamente."""
    if not diretorio.exists():
        return []
    arquivos = []
    for ext in extensoes:
        arquivos.extend(diretorio.rglob(f"*{ext}"))
    return sorted(set(arquivos))

def gerar_mapa() -> str:
    """Gera o mapa completo em Markdown."""
    linhas = [
        f"# 🗺️ Mapa do Projeto Kael",
        f"",
        f"> Gerado automaticamente em {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        f"> Use este documento para verificação e manutenção do projeto.",
        f"",
        f"---",
        f"",
    ]
    
    # ============ VISÃO GERAL ============
    linhas.append("## 📊 Visão Geral")
    linhas.append("")
    linhas.append("| Métrica | Valor |")
    linhas.append("| :--- | :--- |")
    
    py_files = listar_arquivos(BASE, [".py"])
    kt_files = listar_arquivos(BASE / "android_assist", [".kt"])
    json_files = listar_arquivos(BASE / "apis", [".json"])
    
    linhas.append(f"| Arquivos Python | {len(py_files)} |")
    linhas.append(f"| Arquivos Kotlin | {len(kt_files)} |")
    linhas.append(f"| APIs configuradas | {len(json_files)} |")
    linhas.append(f"| Plugins | {len(listar_arquivos(BASE / 'plugins', ['.py'])) - 1} |")
    linhas.append(f"| Skills | {len(listar_arquivos(BASE / 'skills', ['.py']))} |")
    linhas.append(f"| Core modules | {len(listar_arquivos(BASE / 'core', ['.py']))} |")
    linhas.append("")
    
    # ============ BACKEND PYTHON ============
    linhas.append("---")
    linhas.append("")
    linhas.append("## 🐍 Backend Python")
    linhas.append("")
    
    secoes = [
        ("core", "Módulos Core (infraestrutura)"),
        ("skills", "Skills (habilidades do agente)"),
        ("agents", "Agentes (loops autônomos)"),
        ("plugins", "Plugins (extensões dinâmicas)"),
        ("routes", "Rotas HTTP (API Flask)"),
        ("tools", "Ferramentas (comandos)"),
        ("commands", "Comandos (handlers)"),
        ("web", "Web (dashboard)"),
        ("scripts", "Scripts utilitários"),
    ]
    
    for pasta, titulo in secoes:
        dir_path = BASE / pasta
        arquivos = listar_arquivos(dir_path, [".py"])
        if not arquivos:
            continue
        
        linhas.append(f"### {titulo} (`{pasta}/`)")
        linhas.append("")
        linhas.append("| Arquivo | Classes | Funções | Descrição |")
        linhas.append("| :--- | :--- | :--- | :--- |")
        
        for arq in arquivos:
            if arq.name == "__init__.py" and pasta != "plugins":
                continue
            info = extrair_info_python(arq)
            classes = ", ".join(c["nome"] for c in info["classes"]) or "-"
            funcoes = ", ".join(f["nome"] for f in info["funcoes"][:5]) or "-"
            if len(info["funcoes"]) > 5:
                funcoes += f" (+{len(info['funcoes'])-5})"
            doc = info["docstring"].replace("|", "\\|").replace("\n", " ")[:80] or "-"
            linhas.append(f"| `{arq.name}` | {classes} | {funcoes} | {doc} |")
        
        linhas.append("")
    
    # ============ APK KOTLIN ============
    linhas.append("---")
    linhas.append("")
    linhas.append("## 📱 APK Kotlin (`android_assist/`)")
    linhas.append("")
    linhas.append("| Arquivo | Função |")
    linhas.append("| :--- | :--- |")
    
    kotlin_desc = {
        "KaelAssistActivity.kt": "Activity principal - UI do chat, menu, persistência",
        "KaelAssistSession.kt": "Sessão de voz - integração com assistente do Android",
        "KaelAssistService.kt": "Service background - mantém Kael ativo",
        "KaelRecognitionService.kt": "Reconhecimento de voz - speech-to-text",
        "KaelDatabase.kt": "SQLite - persistência de conversas",
        "KaelWebSocket.kt": "Cliente WebSocket - comunicação multi-dispositivo",
    }
    
    for arq in kt_files:
        desc = kotlin_desc.get(arq.name, "Componente Kotlin")
        linhas.append(f"| `{arq.name}` | {desc} |")
    
    linhas.append("")
    
    # ============ CONFIGURAÇÕES ============
    linhas.append("---")
    linhas.append("")
    linhas.append("## ⚙️ Configurações")
    linhas.append("")
    linhas.append("| Arquivo/Pasta | Função | Sensível |")
    linhas.append("| :--- | :--- | :--- |")
    linhas.append("| `apis/*.json` | Chaves de API (Groq, Gemini, Nvidia, OpenAI) | 🔴 SIM (no .gitignore) |")
    linhas.append("| `config_apis.json` | Config legado de APIs | 🔴 SIM (no .gitignore) |")
    linhas.append("| `data/*.json` | Estado volátil (cache, watchdog, notas) | 🟡 Parcial |")
    linhas.append("| `data/*.db` | Bancos SQLite (conversas, memória) | 🟡 Parcial |")
    linhas.append("")
    
    # ============ DEPENDÊNCIAS ============
    linhas.append("---")
    linhas.append("")
    linhas.append("## 📦 Dependências Externas")
    linhas.append("")
    linhas.append("| Pacote | Uso | Status |")
    linhas.append("| :--- | :--- | :--- |")
    linhas.append("| `flask` | Dashboard web (porta 8001) | ✅ Instalado |")
    linhas.append("| `websockets` | Servidor WebSocket (porta 8765) | ✅ Instalado |")
    linhas.append("| `requests` | Chamadas HTTP às APIs | ✅ Instalado |")
    linhas.append("| `sqlite3` | Bancos locais | ✅ Nativo |")
    linhas.append("| `llama.cpp` | Fallback offline (porta 8080) | ⚠️ Opcional |")
    linhas.append("| `godot` | Bridge de testes de jogos | ⚠️ Opcional |")
    linhas.append("")
    
    # ============ PORTAS ============
    linhas.append("---")
    linhas.append("")
    linhas.append("## 🌐 Portas Utilizadas")
    linhas.append("")
    linhas.append("| Porta | Serviço | Protocolo |")
    linhas.append("| :--- | :--- | :--- |")
    linhas.append("| 8000 | Kael API (Flask) | HTTP |")
    linhas.append("| 8001 | Dashboard Web | HTTP |")
    linhas.append("| 8080 | llama.cpp server | HTTP |")
    linhas.append("| 8765 | WebSocket multi-dispositivo | WS |")
    linhas.append("")
    
    # ============ FLUXO DE DADOS ============
    linhas.append("---")
    linhas.append("")
    linhas.append("## 🔄 Fluxo de Dados")
    linhas.append("")
    linhas.append("```")
    linhas.append("┌─────────────────────────────────────────────────┐")
    linhas.append("│  APK Kael Assist (Kotlin)                       │")
    linhas.append("│  - UI chat + menu ☰                            │")
    linhas.append("│  - SQLite (conversas)                           │")
    linhas.append("│  - WebSocket client (porta 8765)                │")
    linhas.append("└────────────────────┬────────────────────────────┘")
    linhas.append("                     │ HTTP POST /chat")
    linhas.append("                     ▼")
    linhas.append("┌─────────────────────────────────────────────────┐")
    linhas.append("│  Kael API (Flask - porta 8000)                  │")
    linhas.append("│  - routes/chat_routes.py (roteador)             │")
    linhas.append("│  - plugins/ (handlers dinâmicos)                │")
    linhas.append("│  - commands/autonomo.py (loop ReAct)            │")
    linhas.append("└────────────────────┬────────────────────────────┘")
    linhas.append("                     │")
    linhas.append("         ┌───────────┼───────────┐")
    linhas.append("         ▼           ▼           ▼")
    linhas.append("┌─────────────┐ ┌──────────┐ ┌──────────────┐")
    linhas.append("│ api_caller  │ │ executor │ │  watchdog    │")
    linhas.append("│ + cache     │ │ (sandbox)│ │  (recursos)  │")
    linhas.append("│ + fallback  │ └──────────┘ └──────────────┘")
    linhas.append("│ (llama.cpp) │")
    linhas.append("└──────┬──────┘")
    linhas.append("       │")
    linhas.append("       ▼")
    linhas.append("┌─────────────────────────────────────────────────┐")
    linhas.append("│  APIs Externas: Groq → Gemini → Nvidia          │")
    linhas.append("│  Fallback: llama.cpp local (porta 8080)         │")
    linhas.append("└─────────────────────────────────────────────────┘")
    linhas.append("```")
    linhas.append("")
    
    # ============ COMANDOS DISPONÍVEIS ============
    linhas.append("---")
    linhas.append("")
    linhas.append("## ⌨️ Comandos Disponíveis")
    linhas.append("")
    linhas.append("### Sistema")
    linhas.append("| Comando | Função |")
    linhas.append("| :--- | :--- |")
    linhas.append("| `/status` | Dashboard de recursos |")
    linhas.append("| `/ajuda` | Lista comandos |")
    linhas.append("| `/autonomo <tarefa>` | Modo autônomo (ReAct) |")
    linhas.append("")
    linhas.append("### Plugins")
    linhas.append("| Comando | Função |")
    linhas.append("| :--- | :--- |")
    linhas.append("| `/calc <expressão>` | Calculadora |")
    linhas.append("| `/clima [cidade]` | Clima simulado |")
    linhas.append("| `/traduzir <texto>` | Tradução PT↔EN |")
    linhas.append("| `/agora` | Hora atual |")
    linhas.append("| `/timer <segundos>` | Countdown |")
    linhas.append("| `/nota <texto>` | Salvar nota |")
    linhas.append("| `/nota` (vazio) | Listar notas |")
    linhas.append("")
    
    # ============ MANUTENÇÃO ============
    linhas.append("---")
    linhas.append("")
    linhas.append("## 🔧 Manutenção")
    linhas.append("")
    linhas.append("### Comandos Úteis")
    linhas.append("```bash")
    linhas.append("# Gerar este mapa")
    linhas.append("python3 scripts/gerar_mapa.py")
    linhas.append("")
    linhas.append("# Verificar integridade")
    linhas.append("find . -name '*.py' -exec python3 -m py_compile {} \\;")
    linhas.append("")
    linhas.append("# Listar APIs configuradas")
    linhas.append("ls -la apis/")
    linhas.append("")
    linhas.append("# Ver logs recentes")
    linhas.append("tail -50 kael.log")
    linhas.append("```")
    linhas.append("")
    linhas.append("### Backup")
    linhas.append("```bash")
    linhas.append("# Backup completo (exceto .gitignore)")
    linhas.append("tar -czf kael_backup_$(date +%Y%m%d).tar.gz --exclude='.git' --exclude='apis' Kael_ia/")
    linhas.append("")
    linhas.append("# Backup só das chaves (manual)")
    linhas.append("cp -r apis/ ~/backup_chaves_kael/")
    linhas.append("```")
    linhas.append("")
    
    # ============ ROADMAP ============
    linhas.append("---")
    linhas.append("")
    linhas.append("## 🗓️ Roadmap Futuro")
    linhas.append("")
    linhas.append("- [ ] Integrar vector_store no react_loop (memória contextual real)")
    linhas.append("- [ ] Dashboard web com autenticação")
    linhas.append("- [ ] Plugin de imagem (geração via API)")
    linhas.append("- [ ] Plugin de música (controle do player)")
    linhas.append("- [ ] Multi-modelo distribuído (celular + PC)")
    linhas.append("- [ ] Marketplace de plugins (comunidade)")
    linhas.append("")
    linhas.append("---")
    linhas.append("")
    linhas.append(f"*Documento gerado automaticamente. Última atualização: {datetime.now().strftime('%d/%m/%Y %H:%M')}*")
    
    return "\n".join(linhas)

if __name__ == "__main__":
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    mapa = gerar_mapa()
    OUTPUT.write_text(mapa, encoding="utf-8")
    print(f"✅ Mapa gerado: {OUTPUT}")
    print(f"📊 Tamanho: {len(mapa)} caracteres")
    print(f"📄 Linhas: {mapa.count(chr(10))}")
