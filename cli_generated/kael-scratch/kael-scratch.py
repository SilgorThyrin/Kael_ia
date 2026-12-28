import argparse
import json
import os
import sys


def listar_arquivos(diretorio, formato_json):
    if not os.path.isdir(diretorio):
        print(f"Erro: O caminho '{diretorio}' nao e um diretorio valido.", file=sys.stderr)
        sys.exit(1)
        
    arquivos_py = []
    for raiz, _, arquivos in os.walk(diretorio):
        for arquivo in arquivos:
            if arquivo.endswith(".py"):
                caminho_completo = os.path.join(raiz, arquivo)
                arquivos_py.append(caminho_completo)
                
    if formato_json:
        dados = {'files': arquivos_py, 'count': len(arquivos_py)}
        print(json.dumps(dados, indent=4))
    else:
        if not arquivos_py:
            print("Nenhum arquivo .py encontrado.")
        else:
            for arq in arquivos_py:
                print(arq)


def main():
    parser = argparse.ArgumentParser(description="kael-scratch filesystem CLI para listar arquivos .py")
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    parser_list = subparsers.add_parser("list-py", help="Lista arquivos .py de um diretorio")
    parser_list.add_argument("dir", type=str, help="Diretorio a ser explorado")
    parser_list.add_argument("--json", action="store_true", help="Retorna a saida em formato JSON")
    
    args = parser.parse_args()
    
    if args.command == "list-py":
        listar_arquivos(args.dir, args.json)


if __name__ == "__main__":
    main()
