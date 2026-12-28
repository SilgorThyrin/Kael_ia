"""Cliente LLM do agente Kael com function calling nativo (OpenAI-compat).

Ordem de tentativa: llama-server local (8080) -> APIs cloud configuradas
(core.api_caller._carregar_candidatos). Se o provedor não suportar tools,
repete a chamada sem tools e o loop usa o protocolo JSON de fallback.
"""
import json
import os
import re
from pathlib import Path
import requests

BASE_DIR = Path(__file__).resolve().parent.parent

def _url_local() -> str:
    env = os.getenv("KAEL_LLM_URL", "").strip()
    if env: return env.rstrip("/")
    try:
        cfg = json.loads((BASE_DIR / "config" / "config.json").read_text(encoding="utf-8"))
        url = str(cfg.get("ollama_url") or "").strip()
        if url: return url.rstrip("/")
    except Exception: pass
    return "http://127.0.0.1:8080"

def extrair_json_acao(texto: str) -> dict | None:
    if not texto: return None
    candidatos = []
    for m in re.finditer(r"`(?:json)?\s*(\{[\s\S]*?\})\s*`", texto):
        candidatos.append(m.group(1))
    inicio, fim = texto.find("{"), texto.rfind("}")
    if inicio != -1 and fim > inicio: candidatos.append(texto[inicio:fim + 1])
    for bruto in candidatos:
        try:
            obj = json.loads(bruto)
            if isinstance(obj, dict): return obj
        except json.JSONDecodeError: continue
    return None

def _normalizar_tool_calls(message: dict) -> list:
    calls = []
    for i, tc in enumerate(message.get("tool_calls") or []):
        fn = tc.get("function") or {}
        nome, args = fn.get("name") or "", fn.get("arguments") or {}
        if isinstance(args, str):
            try: args = json.loads(args) if args.strip() else {}
            except json.JSONDecodeError: args = {}
        if not isinstance(args, dict): args = {}
        if nome: calls.append({"id": tc.get("id") or f"call_{i}", "name": nome, "arguments": args})
    return calls

class LLMClient:
    def __init__(self, url_local: str | None = None, timeout: int = 180):
        self.url_local = (url_local or _url_local()).rstrip("/")
        self.timeout = timeout

    def _post(self, url: str, payload: dict, headers: dict | None = None) -> dict:
        r = requests.post(url, json=payload, headers=headers or {}, timeout=self.timeout)
        r.raise_for_status()
        return r.json()

    def _provedores(self):
        # Wake-on-demand: acorda o motor local se estiver dormindo e registra atividade
        try:
            from core.kael_sleep import registrar_atividade, garantir_motor
            registrar_atividade()
            garantir_motor()
        except Exception:
            pass
        yield {"provedor": "local", "url": self.url_local + "/v1/chat/completions", "model": "local", "headers": {}}
        try:
            from core.api_caller import _carregar_candidatos
            for cand in _carregar_candidatos():
                yield {"provedor": cand["provedor"], "url": cand["base_url"].rstrip("/") + "/chat/completions", "model": cand["model"], "headers": {"Authorization": f"Bearer {cand['api_key']}"}}
        except Exception: return

    def chat(self, messages: list, tools: list | None = None, temperature: float = 0.2, max_tokens: int = 1200) -> dict:
        erros = []
        for prov in self._provedores():
            payload = {"model": prov["model"], "messages": messages, "temperature": temperature, "max_tokens": max_tokens, "stream": False}
            if tools:
                payload["tools"], payload["tool_choice"] = tools, "auto"
            try:
                data = self._post(prov["url"], payload, prov["headers"])
            except requests.HTTPError as e:
                status = e.response.status_code if e.response is not None else 0
                if tools and status in (400, 404, 422):
                    payload.pop("tools", None); payload.pop("tool_choice", None)
                    try: data = self._post(prov["url"], payload, prov["headers"])
                    except Exception as e2:
                        erros.append(f"{prov['provedor']}: {type(e2).__name__} {str(e2)[:80]}"); continue
                    msg = (data.get("choices") or [{}])[0].get("message") or {}
                    return {"content": msg.get("content") or "", "tool_calls": [], "origem": prov["provedor"], "protocolo": "json"}
                erros.append(f"{prov['provedor']}: HTTP {status} {str(e)[:80]}"); continue
            except Exception as e:
                erros.append(f"{prov['provedor']}: {type(e).__name__} {str(e)[:80]}"); continue
            
            msg = (data.get("choices") or [{}])[0].get("message") or {}
            calls = _normalizar_tool_calls(msg)
            return {"content": msg.get("content") or "", "tool_calls": calls, "origem": prov["provedor"], "protocolo": "tools" if tools else "json"}
        raise RuntimeError("Nenhum provedor LLM respondeu: " + " | ".join(erros))
