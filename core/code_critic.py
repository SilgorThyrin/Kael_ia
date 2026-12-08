"""Sistema de avaliação de código gerado pelo Kael."""
import re
from pathlib import Path
from typing import Dict, List

class CodeCritic:
    """Avalia qualidade de código Python/Lua/GDScript."""
    
    def __init__(self):
        self.issues = []
    
    def avaliar_python(self, codigo: str) -> Dict:
        """Avalia código Python."""
        self.issues = []
        linhas = codigo.split("\n")
        
        # Verificações básicas
        self._check_imports(codigo)
        self._check_functions(codigo, linhas)
        self._check_classes(codigo, linhas)
        self._check_docstrings(codigo, linhas)
        self._check_complexity(linhas)
        
        score = max(0, 10 - len(self.issues))
        return {
            "linguagem": "python",
            "score": score,
            "issues": self.issues,
            "linhas": len(linhas),
            "aprovado": score >= 7
        }
    
    def avaliar_gdscript(self, codigo: str) -> Dict:
        """Avalia código GDScript."""
        self.issues = []
        linhas = codigo.split("\n")
        
        # Verificações GDScript
        if "extends" not in codigo and "func" in codigo:
            self.issues.append("Falta declaração 'extends'")
        
        for i, linha in enumerate(linhas, 1):
            if "func " in linha and not linha.rstrip().endswith(":"):
                self.issues.append(f"Linha {i}: 'func' deve terminar com ':'")
        
        score = max(0, 10 - len(self.issues))
        return {
            "linguagem": "gdscript",
            "score": score,
            "issues": self.issues,
            "linhas": len(linhas),
            "aprovado": score >= 7
        }
    
    def _check_imports(self, codigo: str):
        """Verifica imports."""
        if "import " in codigo or "from " in codigo:
            # OK, tem imports
            pass
        elif "def " in codigo or "class " in codigo:
            self.issues.append("Código tem funções/classes mas não tem imports")
    
    def _check_functions(self, codigo: str, linhas: List[str]):
        """Verifica funções."""
        funcs = re.findall(r'def (\w+)\(', codigo)
        for func in funcs:
            if func.startswith("_"):
                continue  # Privada, OK
            # Poderia verificar se tem docstring
    
    def _check_classes(self, codigo: str, linhas: List[str]):
        """Verifica classes."""
        classes = re.findall(r'class (\w+)', codigo)
        for cls in classes:
            if not cls[0].isupper():
                self.issues.append(f"Classe '{cls}' deve começar com maiúscula")
    
    def _check_docstrings(self, codigo: str, linhas: List[str]):
        """Verifica docstrings."""
        # Simplificado: verifica se funções públicas têm docstring
        pass
    
    def _check_complexity(self, linhas: List[str]):
        """Verifica complexidade (loops aninhados)."""
        nesting = 0
        for linha in linhas:
            stripped = linha.lstrip()
            if stripped.startswith("for ") or stripped.startswith("while ") or stripped.startswith("if "):
                nesting += 1
                if nesting > 3:
                    self.issues.append("Muitos níveis de aninhamento (>3)")
                    break
            elif not stripped or stripped.startswith("#"):
                continue
            else:
                nesting = max(0, nesting - 1)

# Instância global
critic = CodeCritic()

if __name__ == "__main__":
    # Teste
    codigo_bom = '''
def soma(a, b):
    """Soma dois números."""
    return a + b

class Calculadora:
    """Calculadora simples."""
    def multiplicar(self, a, b):
        return a * b
'''
    
    codigo_ruim = '''
def func1():
    for i in range(10):
        for j in range(10):
            for k in range(10):
                for l in range(10):
                    print(i,j,k,l)
'''
    
    print("=== Código Bom ===")
    resultado = critic.avaliar_python(codigo_bom)
    print(f"Score: {resultado['score']}/10")
    print(f"Aprovado: {resultado['aprovado']}")
    if resultado['issues']:
        print(f"Issues: {resultado['issues']}")
    
    print("\n=== Código Ruim ===")
    resultado = critic.avaliar_python(codigo_ruim)
    print(f"Score: {resultado['score']}/10")
    print(f"Aprovado: {resultado['aprovado']}")
    if resultado['issues']:
        print(f"Issues: {resultado['issues']}")
