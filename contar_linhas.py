import os
import sys

def contar_linhas_arquivo(caminho):
    """Conta as linhas de um arquivo."""
    try:
        with open(caminho, 'r', encoding='utf-8') as f:
            return sum(1 for _ in f)
    except (IOError, UnicodeDecodeError) as e:
        print(f"  [ERRO] Não foi possível ler {caminho}: {e}")
        return 0

def main():
    if len(sys.argv) > 1:
        diretorio = sys.argv[1]
    else:
        diretorio = '.'

    if not os.path.isdir(diretorio):
        print(f"Erro: '{diretorio}' não é um diretório válido.")
        sys.exit(1)

    total_linhas = 0
    total_arquivos = 0
    resultados = []

    for raiz, dirs, arquivos in os.walk(diretorio):
        for arquivo in arquivos:
            if arquivo.endswith('.py'):
                caminho_completo = os.path.join(raiz, arquivo)
                linhas = contar_linhas_arquivo(caminho_completo)
                resultados.append((caminho_completo, linhas))
                total_linhas += linhas
                total_arquivos += 1

    print(f"{'Arquivo':<60} {'Linhas':>8}")
    print("-" * 70)
    for caminho, linhas in sorted(resultados):
        print(f"{caminho:<60} {linhas:>8}")

    print("-" * 70)
    print(f"Total de arquivos .py: {total_arquivos}")
    print(f"Total de linhas:        {total_linhas}")

if __name__ == '__main__':
    main()
