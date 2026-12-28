"""Instalador Inteligente do Kael: Detecta hardware e baixa o modelo ideal."""
from __future__ import annotations
import os
import sys
import platform
import subprocess
import urllib.request
from pathlib import Path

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
    },
    "windows_openset": {
        "nome": "OpenSet-LLM Qwen 27B Ternário (CPU)",
        "url": "https://huggingface.co/opensetlabs/qwen-27b-ternary/resolve/main/model.bin",
        "tamanho_mb": "~5 GB",
        "tipo": "openset"
    }
}

def obter_ram_gb() -> float:
    try:
        import psutil
        return psutil.virtual_memory().total / (1024**3)
    except ImportError:
        return 4.0

def detectar_gpu_windows() -> bool:
    if platform.system() != "Windows":
        return False
    try:
        resultado = subprocess.run(["nvidia-smi"], capture_output=True, text=True)
        return resultado.returncode == 0
    except FileNotFoundError:
        return False

def detectar_avx512() -> bool:
    """Detecta se a CPU suporta AVX-512 (requisito do OpenSet-LLM)."""
    if platform.system() != "Windows":
        return False
    try:
        # Usa o PowerShell para checar instruções da CPU
        script = """
        $cpu = Get-CimInstance Win32_Processor
        Write-Output $cpu.Name
        """
        resultado = subprocess.run(
            ["powershell", "-Command", script],
            capture_output=True, text=True, timeout=10
        )
        cpu_name = resultado.stdout.strip().lower()
        # CPUs modernas Intel (10ª gen+) e AMD (Zen 4+) suportam AVX-512 ou equivalente
        intel_moderno = any(x in cpu_name for x in ["i5-1", "i7-1", "i9-1", "ultra"])
        amd_moderno = any(x in cpu_name for x in ["ryzen 7 7", "ryzen 9 7", "ryzen 7 8", "ryzen 9 8"])
        return intel_moderno or amd_moderno
    except Exception:
        return False

def baixar_arquivo(url: str, destino: Path):
    print(f"\n⬇️  Iniciando download de: {destino.name}")
    print("⏳ Isso pode levar vários minutos...\n")
    
    def reporthook(block_num, block_size, total_size):
        if total_size > 0:
            downloaded = block_num * block_size
            percent = min(100, int((downloaded / total_size) * 100))
            mb_down = downloaded / (1024 * 1024)
            mb_total = total_size / (1024 * 1024)
            print(f"\r📦 Progresso: {percent}% ({mb_down:.1f} MB / {mb_total:.1f} MB)", end="")

    try:
        urllib.request.urlretrieve(url, destino, reporthook)
        print("\n✅ Download concluído!")
    except Exception as e:
        print(f"\n❌ Erro no download: {e}")
        sys.exit(1)

def instalar_openset_windows():
    """Executa o script PowerShell de instalação do OpenSet-LLM."""
    script_path = Path(__file__).resolve().parent / "instalar_openset_windows.ps1"
    if not script_path.exists():
        print("❌ Script instalar_openset_windows.ps1 não encontrado.")
        return False
    
    print("\n🐘 Instalando OpenSet-LLM (Cérebro de Elefante 27B)...")
    try:
        subprocess.run(
            ["powershell", "-ExecutionPolicy", "Bypass", "-File", str(script_path)],
            check=True
        )
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Falha na instalação do OpenSet: {e}")
        return False

def main():
    print("="*70)
    print(" 🤖 KAEL: INSTALADOR INTELIGENTE DE AMBIENTE E MODELO")
    print("="*70)
    print("\n⚠️  AVISO IMPORTANTE SOBRE ARQUITETURA:")
    print("   O Kael usa llama.cpp (binário) ou OpenAI-compatible APIs.")
    print("   NÃO instale pacotes Python como 'ollama' ou 'duckduckgo-search'")
    print("   manualmente no Termux, pois exigem compilação Rust e falham.")
    print("="*70)

    is_android = 'ANDROID_ROOT' in os.environ or 'termux' in os.environ.get('PREFIX', '').lower()
    is_windows = platform.system() == "Windows"
    ram_gb = obter_ram_gb()
    tem_gpu = detectar_gpu_windows()
    tem_avx512 = detectar_avx512() if is_windows else False

    print(f"\n🔍 Analisando seu sistema...")
    print(f"   - SO: {'Android (Termux)' if is_android else 'Windows' if is_windows else 'Linux'}")
    print(f"   - RAM: ~{ram_gb:.1f} GB")
    if is_windows:
        print(f"   - GPU NVIDIA: {'Sim' if tem_gpu else 'Não'}")
        print(f"   - CPU com AVX-512: {'Sim' if tem_avx512 else 'Não (OpenSet indisponível)'}")

    # Seleção do modelo
    modelo_escolhido = None
    instalar_openset_tambem = False

    if is_android:
        modelo_escolhido = MODELOS["android_leve"] if ram_gb < 3.5 else MODELOS["android_medio"]
    elif is_windows:
        if tem_avx512 and ram_gb >= 8:
            print("\n💡 Seu PC é compatível com o OpenSet-LLM (27B em CPU)!")
            print("   Isso libera sua GPU para o Roblox Studio enquanto a IA roda na CPU.")
            escolha = input("\nDeseja instalar o OpenSet-LLM junto? (S/n): ").strip().lower()
            if escolha not in ['n', 'nao', 'não']:
                instalar_openset_tambem = True
                modelo_escolhido = MODELOS["windows_openset"]
            else:
                modelo_escolhido = MODELOS["windows_pesado"]
        elif tem_gpu and ram_gb >= 6:
            modelo_escolhido = MODELOS["windows_pesado"]
        else:
            modelo_escolhido = MODELOS["android_leve"]
    else:
        modelo_escolhido = MODELOS["android_leve"] if ram_gb < 6 else MODELOS["windows_pesado"]

    print(f"\n💡 Recomendação: {modelo_escolhido['nome']}")
    print(f"   Tamanho: {modelo_escolhido['tamanho_mb']}")
    
    confirmacao = input("\nProsseguir com a instalação? (S/n): ").strip().lower()
    if confirmacao in ['n', 'nao', 'não']:
        print("Instalação cancelada.")
        sys.exit(0)

    # Preparação
    print("\n⚙️  Preparando ambiente...")
    base_dir = Path(__file__).resolve().parent.parent
    modelos_dir = Path.home() / "modelos"
    modelos_dir.mkdir(parents=True, exist_ok=True)
    
    destino_modelo = modelos_dir / "modelo_local.gguf"
    
    # Download (apenas se não for OpenSet, que tem seu próprio instalador)
    if modelo_escolhido.get("tipo") != "openset":
        if destino_modelo.exists():
            print(f"\n⚠️  Modelo já existe em {modelos_dir}.")
            sobrescrever = input("Baixar novamente? (s/N): ").strip().lower()
            if sobrescrever == 's':
                baixar_arquivo(modelo_escolhido["url"], destino_modelo)
        else:
            baixar_arquivo(modelo_escolhido["url"], destino_modelo)
    
    # Instalar OpenSet se solicitado
    if instalar_openset_tambem:
        instalar_openset_windows()

    # Dependências
    print("\n📦 Instalando dependências Python...")
    req_file = base_dir / "requirements.txt"
    if req_file.exists():
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", str(req_file)])
            print("✅ Dependências instaladas.")
        except subprocess.CalledProcessError:
            print("⚠️  Falha em algumas dependências.")

    print("\n" + "="*70)
    print(" 🎉 INSTALAÇÃO DO KAEL CONCLUÍDA!")
    if instalar_openset_tambem:
        print(" 🐘 OpenSet-LLM (27B) instalado! Execute 'iniciar_openset.bat' para ativar.")
    print(f" 📂 Modelo salvo em: {modelos_dir}")
    print(" 🚀 Para iniciar: python kael_app.py start")
    print("="*70 + "\n")

if __name__ == "__main__":
    main()
