import re
"""Pipeline Godot: gerar código GDScript via APIs cloud."""
from core.orchestrator import orchestrator

class GodotPipeline:
    def __init__(self):
        self.templates = {
            "jogador_2d": """extends CharacterBody2D

@export var velocidade = 300.0
@export var forca_pulo = -400.0

const GRAVIDADE = 980.0

func _physics_process(delta):
    # Gravidade
    if not is_on_floor():
        velocity.y += GRAVIDADE * delta
    
    # Movimento horizontal
    var direcao = Input.get_axis("esquerda", "direita")
    if direcao:
        velocity.x = direcao * velocidade
    else:
        velocity.x = move_toward(velocity.x, 0, velocidade)
    
    # Pulo
    if Input.is_action_just_pressed("pular") and is_on_floor():
        velocity.y = forca_pulo
    
    move_and_slide()
""",
            "inimigo_basico": """extends CharacterBody2D

@export var velocidade = 100.0
@export var distancia_patrulha = 200.0

var direcao = 1
var posicao_inicial: Vector2

func _ready():
    posicao_inicial = position

func _physics_process(delta):
    velocity.x = velocidade * direcao
    
    if abs(position.x - posicao_inicial.x) > distancia_patrulha:
        direcao *= -1
        $Sprite2D.flip_h = direcao < 0
    
    move_and_slide()
""",
            "coletavel": """extends Area2D

@export var valor = 10

func _on_body_entered(body):
    if body.is_in_group("jogador"):
        body.pontuacao += valor
        queue_free()
"""
        }
    
    def gerar_codigo(self, tipo: str, customizacoes: dict = None) -> dict:
        """Gera código GDScript baseado em template + customizações."""
        if tipo not in self.templates:
            return {"sucesso": False, "erro": f"Template '{tipo}' não encontrado"}
        
        codigo = self.templates[tipo]
        
        # Aplicar customizações com regex para substituir valor completo
        if customizacoes:
            for chave, valor in customizacoes.items():
                # Substitui "@export var chave = <qualquer_coisa>" por novo valor
                pattern = rf"@export var {chave} = [^\n]+"
                replacement = f"@export var {chave} = {valor}"
                codigo = re.sub(pattern, replacement, codigo)
        
        return {
            "sucesso": True,
            "tipo": tipo,
            "codigo": codigo,
            "tamanho": len(codigo)
        }
    
    def validar_sintaxe(self, codigo: str) -> dict:
        """Valida sintaxe GDScript (verificação básica)."""
        erros = []
        
        # Verifica indentação
        linhas = codigo.split('\n')
        for i, linha in enumerate(linhas, 1):
            if linha.strip() and not linha.startswith((' ', '\t', '#', 'extends', 'var', 'const', 'func', 'if', 'else', 'elif', 'for', 'while', 'return', 'pass')):
                if not any(linha.startswith(prefix) for prefix in ['@', 'var ', 'const ', 'func ', 'if ', 'else:', 'elif ', 'for ', 'while ', 'return ', 'pass']):
                    erros.append(f"Linha {i}: possível erro de sintaxe")
        
        # Verifica balanceamento de blocos (func/end não existe em GDScript)
        # GDScript usa indentação, não end. Verifica apenas consistência de func
        funcs = len([l for l in linhas if l.strip().startswith('func ')])
        if funcs == 0 and 'func ' in codigo:
            erros.append("Possível erro: 'func' encontrado mas não detectado")
        
        return {
            "valido": len(erros) == 0,
            "erros": erros,
            "linhas": len(linhas)
        }

godot = GodotPipeline()
