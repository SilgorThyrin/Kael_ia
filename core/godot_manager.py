import os
from pathlib import Path

BASE_PROJETOS = Path.home() / "Projetos"

TEMPLATE_PROJECT_GODOT = """[application]
config/name="{nome}"
config/features=PackedStringArray("4.3", "Forward Plus")
run/main_scene="res://scenes/main.tscn"

[display]
window/size/viewport_width=1280
window/size/viewport_height=720

[input]
move_left={
"deadzone": 0.5,
"events": [Object(InputEventKey,"resource_local_to_scene":false,"resource_name":"","device":-1,"window_id":0,"alt_pressed":false,"shift_pressed":false,"ctrl_pressed":false,"meta_pressed":false,"pressed":false,"keycode":0,"physical_keycode":65,"key_label":0,"unicode":97,"location":0,"echo":false,"script":null)
]
}
move_right={
"deadzone": 0.5,
"events": [Object(InputEventKey,"resource_local_to_scene":false,"resource_name":"","device":-1,"window_id":0,"alt_pressed":false,"shift_pressed":false,"ctrl_pressed":false,"meta_pressed":false,"pressed":false,"keycode":0,"physical_keycode":68,"key_label":0,"unicode":100,"location":0,"echo":false,"script":null)
]
}
jump={
"deadzone": 0.5,
"events": [Object(InputEventKey,"resource_local_to_scene":false,"resource_name":"","device":-1,"window_id":0,"alt_pressed":false,"shift_pressed":false,"ctrl_pressed":false,"meta_pressed":false,"pressed":false,"keycode":0,"physical_keycode":32,"key_label":0,"unicode":32,"location":0,"echo":false,"script":null)
]
}
"""

TEMPLATE_MAIN_TSCN = """[gd_scene load_steps=3 format=3]

[ext_resource type="Script" path="res://scripts/main.gd" id="1"]

[node name="Main" type="Node2D"]

[node name="Camera2D" type="Camera2D" parent="."]

[node name="Player" type="CharacterBody2D" parent="."]
script = ExtResource("1")

[node name="Sprite" type="Sprite2D" parent="Player"]

[node name="CollisionShape2D" type="CollisionShape2D" parent="Player"]
"""

TEMPLATE_MAIN_GD = """extends CharacterBody2D

const SPEED = 300.0
const JUMP_VELOCITY = -400.0
var gravity = ProjectSettings.get_setting("physics/2d/default_gravity")

func _physics_process(delta):
    if not is_on_floor():
        velocity.y += gravity * delta
    if Input.is_action_just_pressed("jump") and is_on_floor():
        velocity.y = JUMP_VELOCITY
    var direction = Input.get_axis("move_left", "move_right")
    if direction:
        velocity.x = direction * SPEED
    else:
        velocity.x = move_toward(velocity.x, 0, SPEED)
    move_and_slide()
"""

def criar_projeto(nome, tipo="plataforma_2d"):
    nome = nome.strip().replace(" ", "_").lower()
    raiz = BASE_PROJETOS / nome
    try:
        (raiz / "scenes").mkdir(parents=True, exist_ok=True)
        (raiz / "scripts").mkdir(parents=True, exist_ok=True)
        (raiz / "assets").mkdir(parents=True, exist_ok=True)
        (raiz / "project.godot").write_bytes(TEMPLATE_PROJECT_GODOT.replace("{nome}", nome).encode("utf-8"))
        (raiz / "scenes" / "main.tscn").write_bytes(TEMPLATE_MAIN_TSCN.encode("utf-8"))
        (raiz / "scripts" / "main.gd").write_bytes(TEMPLATE_MAIN_GD.encode("utf-8"))
        return f"OK Projeto Godot criado em {raiz}\n   tipo: {tipo}\n   cena: main.tscn\n   script: main.gd"
    except Exception as e:
        return f"Falha ao criar projeto: {e}"

def criar_cena(projeto, nome_cena, nodes=None):
    if not nodes:
        nodes = [("Main", "Node2D")]
    projeto = projeto.strip().replace(" ", "_").lower()
    nome_cena = nome_cena.strip().replace(" ", "_").lower()
    caminho = BASE_PROJETOS / projeto / "scenes" / f"{nome_cena}.tscn"
    if not caminho.parent.exists():
        return f"Projeto {projeto} nao existe. Crie primeiro."
    linhas = ["[gd_scene format=3]", ""]
    for n_nome, n_tipo in nodes:
        linhas.append(f'[node name="{n_nome}" type="{n_tipo}"]')
        linhas.append("")
    try:
        caminho.write_text("\n".join(linhas), encoding="utf-8")
        return f"OK Cena criada: {caminho}"
    except Exception as e:
        return f"Falha ao criar cena: {e}"

def criar_script(projeto, nome_script, conteudo):
    projeto = projeto.strip().replace(" ", "_").lower()
    nome_script = nome_script.strip().replace(" ", "_")
    if not nome_script.endswith(".gd"):
        nome_script += ".gd"
    caminho = BASE_PROJETOS / projeto / "scripts" / nome_script
    if not caminho.parent.exists():
        return f"Projeto {projeto} nao existe. Crie primeiro."
    try:
        caminho.write_text(conteudo, encoding="utf-8")
        return f"OK Script criado: {caminho} ({len(conteudo)} chars)"
    except Exception as e:
        return f"Falha ao criar script: {e}"

def listar_projetos():
    if not BASE_PROJETOS.exists():
        return "Pasta ~/Projetos nao existe."
    projetos = []
    for p in BASE_PROJETOS.iterdir():
        if p.is_dir() and (p / "project.godot").exists():
            projetos.append(p.name)
    if not projetos:
        return "Nenhum projeto Godot encontrado."
    return "Projetos Godot:\n" + "\n".join(f"- {n}" for n in projetos)
