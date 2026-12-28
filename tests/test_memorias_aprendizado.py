"""Testes do módulo de memórias de aprendizado."""
import unittest
import os
import tempfile
import json
from unittest.mock import patch
from core.memorias_aprendizado import MemoriaAprendizado


class TestMemoriasAprendizado(unittest.TestCase):
    """Casos de teste para MemoriaAprendizado."""
    
    def setUp(self):
        """Prepara ambiente de teste com cache temporário."""
        self.temp_dir = tempfile.mkdtemp()
        self.cache_file = os.path.join(self.temp_dir, "memorias_test.json")
        
        # Patch do CACHE_FILE para usar diretório temporário
        patch('core.memorias_aprendizado.CACHE_FILE', self.cache_file).start()
        self.memoria = MemoriaAprendizado()
    
    def tearDown(self):
        """Limpa arquivos temporários."""
        patch.stopall()
        if os.path.exists(self.cache_file):
            os.remove(self.cache_file)
        os.rmdir(self.temp_dir)
    
    def test_salvar_com_nota_alta(self):
        """Deve salvar memória quando nota >= 8."""
        resultado = self.memoria.salvar(
            objetivo="função que soma dois números",
            codigo="def soma(a, b):\n    return a + b",
            nota=9.0
        )
        self.assertTrue(resultado)
        self.assertEqual(len(self.memoria.listar()), 1)
    
    def test_rejeitar_nota_baixa(self):
        """Deve rejeitar memória quando nota < 8."""
        resultado = self.memoria.salvar(
            objetivo="função bugada",
            codigo="def bug():\n    return None",
            nota=5.0
        )
        self.assertFalse(resultado)
        self.assertEqual(len(self.memoria.listar()), 0)
    
    def test_deteccao_duplicatas(self):
        """Deve detectar e rejeitar códigos duplicados."""
        codigo = "def exemplo():\n    pass"
        
        # Primeira vez deve salvar
        resultado1 = self.memoria.salvar("objetivo1", codigo, 9.0)
        self.assertTrue(resultado1)
        
        # Segunda vez deve rejeitar (mesmo hash)
        resultado2 = self.memoria.salvar("objetivo2", codigo, 9.5)
        self.assertFalse(resultado2)
        
        self.assertEqual(len(self.memoria.listar()), 1)
    
    def test_buscar_similares(self):
        """Deve retornar soluções similares à query."""
        # Salvar algumas memórias
        self.memoria.salvar("soma de números", "def soma(a, b): return a + b", 9.0)
        self.memoria.salvar("multiplicação", "def mult(a, b): return a * b", 8.5)
        self.memoria.salvar("cálculo de área", "def area(r): return 3.14 * r * r", 9.2)
        
        # Buscar por "soma"
        resultados = self.memoria.buscar("função de soma", top_k=2)
        
        self.assertGreater(len(resultados), 0)
        self.assertIn("soma", resultados[0]['objetivo'])
    
    def test_incrementar_uso(self):
        """Deve incrementar contador de uso."""
        self.memoria.salvar("teste", "def teste(): pass", 9.0)
        
        memorias = self.memoria.listar()
        codigo_hash = memorias[0]['codigo_hash']
        
        # Incrementar 3 vezes
        self.memoria.incrementar_uso(codigo_hash)
        self.memoria.incrementar_uso(codigo_hash)
        self.memoria.incrementar_uso(codigo_hash)
        
        memorias = self.memoria.listar()
        self.assertEqual(memorias[0]['usos'], 3)
    
    def test_deletar(self):
        """Deve remover memória pelo hash."""
        self.memoria.salvar("teste", "def teste(): pass", 9.0)
        
        memorias = self.memoria.listar()
        codigo_hash = memorias[0]['codigo_hash']
        
        resultado = self.memoria.deletar(codigo_hash)
        self.assertTrue(resultado)
        self.assertEqual(len(self.memoria.listar()), 0)
    
    def test_estatisticas(self):
        """Deve calcular estatísticas corretas."""
        self.memoria.salvar("mem1", "def m1(): pass", 9.0)
        self.memoria.salvar("mem2", "def m2(): pass", 8.5)
        
        stats = self.memoria.estatisticas()
        
        self.assertEqual(stats['total'], 2)
        self.assertEqual(stats['media_nota'], 8.75)
    
    def test_persistencia(self):
        """Deve persistir memórias entre instâncias."""
        # Salvar memória
        self.memoria.salvar("teste", "def teste(): pass", 9.0)
        
        # Criar nova instância (deve carregar do cache)
        nova_memoria = MemoriaAprendizado()
        
        self.assertEqual(len(nova_memoria.listar()), 1)


if __name__ == '__main__':
    unittest.main()
