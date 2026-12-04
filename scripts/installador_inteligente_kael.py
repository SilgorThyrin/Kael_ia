"""Instalador Inteligente do Kael: Detecta hardware e baixa o modelo ideal."""
from __future__ import annotations
import os
import sys
import platform
import urllib.request
import subprocess
from pathlib import Path

# URLs dos modelos otimizados (Q4_K_M para equilíbrio entre velocidade e qualidade)
MODELOS = {
    "android_leve": {
        "nome": "Qwen2.5-0.5B-Instruct (Q4_K_M)",
        "url": "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf",
        "tamanho_mb": "~350 MB"
    },
    "android_medio": {
        "nome": "Qwen2.5-1.5B-Instruct (Q4_K_M)",
        "url": "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf",
        "tamanho_mb": "~1 GB"
    },
    "windows_pesado": {
        "nome": "Qwen2.5-7B-Instruct (Q4_K_M)",
        "url": "https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF/resolve/main/qwen2.5-7b-instruct-q4_k_m.gguf",
        "tamanho_mb": "~4.5 GB"
    }
}

def obter_ram_gb() -> float:
    """Tenta obter a RAM total em GB. Fallback para estimativa se falhar."""
    try:
        import psutil
        return psutil.virtual_memory().total / (1024**3)
    except ImportError:
        return 4.0 

def detectar_gpu_windows() -> bool:
    """Verifica se há GPU NVIDIA no Windows."""
    if platform.system() != "Windows":
        return False
    try:
        resultado = subprocess.run(["nvidia-smi"], capture_output=True, text=True)
        return resultado.returncode == 0
    except FileNotFoundError:
        return False

def baixar_arquivo(url: str, destino: Path):
    """Baixa o arquivo com feedback simples no console."""
    print(f"\n⬇️  Iniciando download de: {destino.name}")
    print("⏳ Isso pode levar alguns minutos dependendo da sua internet...\n")
    
    def reporthook(block_num, block_size, total_size):
        if total_size > 0:
            downloaded = block_num * block_size
            percent = min(100, int((downloaded / total_size) * 100))
            mb_down = downloaded / (1024 * 1024)
            mb_total = total_size / (1024 * 1024)
            print(f"\r📦 Progresso: {percent}% ({mb_down:.1f} MB / {mb_total:.1f} MB)", end="")

    try:
        urllib.request.urlretrieve(url, destino, reporthook)
        print("\n✅ Download concluído com sucesso!")
    except Exception as e:
        print(f"\n❌ Erro no download: {e}")
        sys.exit(1)

def main():
    print("="*70)
    print(" 🤖 KAEL: INSTALADOR INTELIGENTE DE AMBIENTE E MODELO")
    print("="*70)
    print("\n⚠️  AVISO IMPORTANTE SOBRE ARQUITETURA:")
    print("   O Kael foi projetado para rodar com llama.cpp (binário) ou Ollama (CLI).")
    print("   Ele se comunica via HTTP local (subprocess/requests).")
    print("   NÃO instale pacotes Python como 'ollama' ou 'duckduckgo-search' manualmente,")
    print("   pois eles exigem compilação Rust e falham no Android/Termux.")
    print("   Este instalador já configura tudo o que é necessário de forma segura.\n")
    print("="*70)

    # 1. Detecção de Ambiente
    is_android = 'ANDROID_ROOT' in os.environ or 'termux' in os.environ.get('PREFIX', '').lower()
    is_windows = platform.system() == "Windows"
    ram_gb = obter_ram_gb()
    tem_gpu = detectar_gpu_windows()

    print(f"\n🔍 Analisando seu sistema...")
    print(f"   - Sistema Operacional: {'Android (Termux)' if is_android else 'Windows' if is_windows else 'Linux Genérico'}")
    print(f"   - RAM Total: ~{ram_gb:.1f} GB")
    if is_windows:
        print(f"   - GPU NVIDIA Detectada: {'Sim' if tem_gpu else 'Não'}")

    # 2. Seleção do Modelo
    modelo_escolhido = None
    if is_android:
        if ram_gb < 3.5:
            modelo_escolhido = MODELOS["android_leve"]
        else:
            modelo_escolhido = MODELOS["android_medio"]
    elif is_windows and tem_gpu and ram_gb >= 6:
        modelo_escolhido = MODELOS["windows_pesado"]
    else:
        modelo_escolhido = MODELOS["android_leve"] if ram_gb < 6 else MODELOS["windows_pesado"]

    print(f"\n💡 Recomendação do Kael: {modelo_escolhido['nome']}")
    print(f"   Tamanho estimado: {modelo_escolhido['tamanho_mb']}")
    
    confirmacao = input("\nDeseja prosseguir com a instalação e download deste modelo? (S/n): ").strip().lower()
    if confirmacao in ['n', 'nao', 'não']:
        print("Instalação cancelada pelo usuário.")
        sys.exit(0)

    # 3. Preparação do Ambiente
    print("\n⚙️  Preparando ambiente...")
    base_dir = Path(__file__).resolve().parent.parent
    modelos_dir = Path.home() / "modelos"
    modelos_dir.mkdir(parents=True, exist_ok=True)
    
    destino_modelo = modelos_dir / "modelo_local.gguf"
    
    # 4. Download
    if destino_modelo.exists():
        print(f"\n⚠️  O arquivo 'modelo_local.gguf' já existe em {modelos_dir}.")
        sobrescrever = input("Deseja baixar novamente e sobrescrever? (s/N): ").strip().lower()
        if sobrescrever != 's':
            print("Mantendo modelo existente.")
        else:
            baixar_arquivo(modelo_escolhido["url"], destino_modelo)
    else:
        baixar_arquivo(modelo_escolhido["url"], destino_modelo)

    # 5. Instalação de Dependências
    print("\n📦 Instalando dependências Python (requirements.txt)...")
    req_file = base_dir / "requirements.txt"
    if req_file.exists():
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", str(req_file)])
            print("✅ Dependências instaladas com sucesso.")
        except subprocess.CalledProcessError:
            print("⚠️  Aviso: Falha ao instalar algumas dependências. Verifique sua conexão.")
    else:
        print("⚠️  Arquivo requirements.txt não encontrado.")

    print("\n" + "="*70)
    print(" 🎉 INSTALAÇÃO DO KAEL CONCLUÍDA!")
    print(f" 📂 Modelo salvo em: {destino_modelo}")
    print(" 🚀 Para iniciar o Kael, execute: python3 kael_app.py start")
    print("="*70 + "\n")

if __name__ == "__main__":
    main()
