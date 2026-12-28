"""#35 Shim OpenAI-Compatível: expõe endpoints /v1/* para clientes OpenAI (Open WebUI, Locally Uncensored, Cursor, etc)."""
import json
import time
import uuid
from typing import Dict, List, Optional
from flask import Blueprint, request, jsonify, Response, stream_with_context

openai_bp = Blueprint("openai_compat", __name__)

# Modelos fictícios (compatíveis com OpenAI)
MODELOS_KAEL = [
    {"id": "kael-0.5b-local", "object": "model", "owned_by": "kael", "context_length": 2048},
    {"id": "kael-cloud", "object": "model", "owned_by": "kael", "context_length": 8192},
    {"id": "gpt-3.5-turbo", "object": "model", "owned_by": "kael", "context_length": 4096},  # Alias para compat
]


@openai_bp.route('/v1/models', methods=['GET'])
def listar_modelos():
    """Lista modelos disponíveis (compatível com OpenAI)."""
    return jsonify({
        "object": "list",
        "data": MODELOS_KAEL
    })


@openai_bp.route('/v1/models/<model_id>', methods=['GET'])
def obter_modelo(model_id: str):
    """Obtém detalhes de um modelo específico."""
    for m in MODELOS_KAEL:
        if m["id"] == model_id:
            return jsonify(m)
    return jsonify({"error": {"message": f"Model {model_id} not found", "type": "invalid_request_error"}}), 404


@openai_bp.route('/v1/chat/completions', methods=['POST'])
def chat_completions():
    """
    Endpoint principal: aceita formato OpenAI e retorna resposta do Kael.
    Suporta stream: true (SSE) e stream: false (JSON completo).
    """
    data = request.get_json(silent=True) or {}
    messages = data.get('messages', [])
    model = data.get('model', 'kael-0.5b-local')
    temperature = data.get('temperature', 0.7)
    max_tokens = data.get('max_tokens', 512)
    stream = data.get('stream', False)
    
    # Extrair última mensagem do usuário
    user_msg = ""
    for m in reversed(messages):
        if m.get('role') == 'user':
            user_msg = m.get('content', '')
            break
    
    if not user_msg:
        return jsonify({"error": {"message": "No user message found", "type": "invalid_request_error"}}), 400
    
    # Chamar cérebro do Kael via HTTP interno (evita import circular)
    try:
        import requests as _req
        resp_interna = _req.post(
            "http://127.0.0.1:8000/chat",
            json={"message": user_msg},
            timeout=120
        )
        resp_interna.raise_for_status()
        dados = resp_interna.json()
        resposta = dados.get("reply") or dados.get("response") or str(dados)
        pensamento = dados.get("thinking", "")
    except Exception as e:
        return jsonify({"error": {"message": str(e), "type": "internal_error"}}), 500
    
    # Formato de resposta OpenAI
    completion_id = f"chatcmpl-{uuid.uuid4().hex[:12]}"
    created = int(time.time())
    
    if stream:
        # Streaming SSE
        def gerar_stream():
            # Chunk inicial
            chunk = {
                "id": completion_id,
                "object": "chat.completion.chunk",
                "created": created,
                "model": model,
                "choices": [{"index": 0, "delta": {"role": "assistant"}, "finish_reason": None}]
            }
            yield f"data: {json.dumps(chunk)}\n\n"
            
            #Chunks de conteúdo
            for linha in resposta.splitlines():
                chunk = {
                    "id": completion_id,
                    "object": "chat.completion.chunk",
                    "created": created,
                    "model": model,
                    "choices": [{"index": 0, "delta": {"content": linha + "\n"}, "finish_reason": None}]
                }
                yield f"data: {json.dumps(chunk)}\n\n"
                time.sleep(0.02)
            
            # Chunk final
            chunk = {
                "id": completion_id,
                "object": "chat.completion.chunk",
                "created": created,
                "model": model,
                "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}]
            }
            yield f"data: {json.dumps(chunk)}\n\n"
            yield "data: [DONE]\n\n"
        
        return Response(stream_with_context(gerar_stream()), mimetype='text/event-stream')
    else:
        # Resposta completa JSON
        return jsonify({
            "id": completion_id,
            "object": "chat.completion",
            "created": created,
            "model": model,
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": resposta},
                "finish_reason": "stop"
            }],
            "usage": {
                "prompt_tokens": len(user_msg.split()),
                "completion_tokens": len(resposta.split()),
                "total_tokens": len(user_msg.split()) + len(resposta.split())
            }
        })


@openai_bp.route('/v1/completions', methods=['POST'])
def completions():
    """Endpoint legado (text completion)."""
    data = request.get_json(silent=True) or {}
    prompt = data.get('prompt', '')
    model = data.get('model', 'kael-0.5b-local')
    
    if not prompt:
        return jsonify({"error": {"message": "No prompt found", "type": "invalid_request_error"}}), 400
    
    try:
        import requests as _req
        resp_interna = _req.post(
            "http://127.0.0.1:8000/chat",
            json={"message": prompt},
            timeout=120
        )
        resp_interna.raise_for_status()
        dados = resp_interna.json()
        resposta = dados.get("reply") or dados.get("response") or str(dados)
    except Exception as e:
        return jsonify({"error": {"message": str(e), "type": "internal_error"}}), 500
    
    completion_id = f"cmpl-{uuid.uuid4().hex[:12]}"
    return jsonify({
        "id": completion_id,
        "object": "text_completion",
        "created": int(time.time()),
        "model": model,
        "choices": [{
            "text": resposta,
            "index": 0,
            "finish_reason": "stop"
        }]
    })
