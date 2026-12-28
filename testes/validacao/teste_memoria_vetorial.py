"""Testes da memória vetorial TF-IDF."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from core.memoria_vetorial import MemoriaVetorial
from pathlib import Path
import tempfile

def teste_adicionar_e_buscar():
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = Path(f.name)
    
    try:
        mem = MemoriaVetorial(db_path)
        mem.adicionar("O cachorro late no quintal", "animal")
        mem.adicionar("O gato mia na sala", "animal")
        mem.adicionar("Python é uma linguagem de programação", "codigo")
        
        resultados = mem.buscar("cachorro latindo", top_k=2)
        assert len(resultados) > 0, "Deveria encontrar resultados"
        assert "cachorro" in resultados[0]["texto"].lower(), "Primeiro resultado deveria ser sobre cachorro"
        print("ok adicionar e buscar")
    finally:
        db_path.unlink()

def teste_busca_vazia():
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = Path(f.name)
    
    try:
        mem = MemoriaVetorial(db_path)
        resultados = mem.buscar("teste")
        assert len(resultados) == 0, "Deveria retornar vazio"
        print("ok busca vazia")
    finally:
        db_path.unlink()

def teste_listar():
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = Path(f.name)
    
    try:
        mem = MemoriaVetorial(db_path)
        mem.adicionar("teste 1")
        mem.adicionar("teste 2")
        lista = mem.listar()
        assert len(lista) == 2, f"Deveria listar 2, veio {len(lista)}"
        print("ok listar")
    finally:
        db_path.unlink()

def teste_remover():
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = Path(f.name)
    
    try:
        mem = MemoriaVetorial(db_path)
        id1 = mem.adicionar("para remover")
        mem.remover(id1)
        resultados = mem.buscar("remover")
        assert len(resultados) == 0, "Deveria estar vazio após remover"
        print("ok remover")
    finally:
        db_path.unlink()

if __name__ == "__main__":
    teste_adicionar_e_buscar()
    teste_busca_vazia()
    teste_listar()
    teste_remover()
    print("TODOS_OS_TESTES_MEMORIA_VETORIAL_OK")
