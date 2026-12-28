#!/usr/bin/env python3
"""CLI kael-pesquisa para consultar o servico local da API Kael."""

import argparse
import json
import sys
import requests

API_URL = "http://127.0.0.1:8000/pesquisa"


def executar_busca(query, output_json=False):
    """Consulta o endpoint de pesquisa da API Kael e exibe o resultado."""
    if not query.strip():
        print("Erro: a consulta nao pode ser vazia.", file=sys.stderr)
        sys.exit(1)

    try:
        resposta = requests.get(API_URL, params={"q": query}, timeout=10)
        resposta.raise_for_status()
    except requests.RequestException as exc:
        print(f"Erro ao consultar a API Kael: {exc}", file=sys.stderr)
        sys.exit(1)

    try:
        dados = resposta.json()
    except ValueError:
        dados = {"resultado": resposta.text}

    if output_json:
        print(json.dumps(dados, ensure_ascii=False, indent=2))
        return

    if isinstance(dados, dict):
        for chave, valor in dados.items():
            if isinstance(valor, (list, dict)):
                print(f"{chave}: {json.dumps(valor, ensure_ascii=False)}")
            else:
                print(f"{chave}: {valor}")
    elif isinstance(dados, list):
        for item in dados:
            if isinstance(item, (dict, list)):
                print(json.dumps(item, ensure_ascii=False))
            else:
                print(item)
    else:
        print(dados)


def criar_parser():
    """Configura o parser CLI com subcomandos."""
    parser = argparse.ArgumentParser(
        prog="kael-pesquisa",
        description="CLI para consultar a API Kael local."
    )
    subparsers = parser.add_subparsers(dest="comando", required=True)

    buscar_parser = subparsers.add_parser(
        "buscar",
        help="Realiza uma busca na API Kael local."
    )
    buscar_parser.add_argument(
        "query",
        nargs="+",
        help="Termo ou frase da consulta."
    )
    buscar_parser.add_argument(
        "--json",
        action="store_true",
        dest="output_json",
        help="Exibe a saida em formato JSON."
    )
    return parser


def main():
    """Ponto de entrada principal da CLI."""
    parser = criar_parser()
    args = parser.parse_args()

    if args.comando == "buscar":
        consulta = " ".join(args.query)
        executar_busca(consulta, output_json=args.output_json)
    else:
        parser.print_help(sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
