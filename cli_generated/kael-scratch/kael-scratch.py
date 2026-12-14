import argparse
import json
import sys


def criar_arquivo(caminho):
    try:
        with open(caminho, 'w') as arquivo:
            pass
        return True
    except Exception as erro:
        print(f"Erro ao criar arquivo: {erro}", file=sys.stderr)
        return False


def main():
    parser = argparse.ArgumentParser(
        description='CLI kael-scratch para filesystem.'
    )
    subparsers = parser.add_subparsers(dest='comando', required=True)

    parser_criar = subparsers.add_subparsers
    scratch_parser = subparsers.add_parser(
        'scratch', help='Cria um arquivo vazio'
    )
    scratch_parser.add_argument(
        '--json', action='store_true', help='Saída em formato JSON'
    )

    args = parser.parse_args()

    caminho = '/tmp/test'
    sucesso = criar_arquivo(caminho)

    if not sucesso:
        sys.exit(1)

    resultado = {'status': 'sucesso', 'path': caminho}

    if args.json:
        print(json.dumps(resultado))
    else:
        print(f"Arquivo criado com sucesso em {caminho}")


if __name__ == '__main__':
    main()
