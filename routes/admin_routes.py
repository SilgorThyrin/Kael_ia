# -*- coding: utf-8 -*-
"""
Rotas administrativas, configurações, aprovações e sandbox do Kael.
"""
import os
import subprocess
import sys
from pathlib import Path
from flask import Blueprint, jsonify, request, send_from_directory

admin_bp = Blueprint("admin_bp", __name__)


def init_admin_routes(
    app,
    *,
    base_dir: Path,
    ctx,
    registry,
    generation_settings_lock,
    available_ollama_models_fn,
    validate_generation_settings_fn,
    save_generation_settings_fn,
    solicitar_permissao_fn=None,
    listar_pendentes_fn=None,
    resolver_permissao_fn=None,
):
    @admin_bp.route("/", methods=["GET"])
    def chat_ui():
        tpl = base_dir / "templates" / "kael_chat.html"
        if tpl.is_file():
            return send_from_directory(base_dir / "templates", "kael_chat.html")
        return send_from_directory(base_dir / "ui", "chat.html")

    @admin_bp.route("/voz/config", methods=["GET", "POST"])
    def voz_config():
        padrao = {
            "perfil": "natural",
            "voz_nome": "",
            "rate": 1.0,
            "pitch": 1.0,
            "auto_falar": False,
        }
        try:
            from scripts import aprendizado_kael as _ap_voz
        except Exception:
            _ap_voz = None

        atual = dict(padrao)
        if _ap_voz and hasattr(_ap_voz, "buscar_aprendizado"):
            salvo = _ap_voz.buscar_aprendizado("voz:config_ativa")
            if salvo:
                try:
                    import json as _json_voz
                    parsed = _json_voz.loads(salvo)
                    if isinstance(parsed, dict):
                        atual.update(parsed)
                except Exception:
                    pass

        if request.method == "GET":
            return jsonify({"ok": True, "config": atual}), 200

        data = request.get_json(silent=True) or {}
        if "perfil" in data and str(data["perfil"]).strip():
            atual["perfil"] = str(data["perfil"]).strip()[:24]
        if "voz_nome" in data:
            atual["voz_nome"] = str(data["voz_nome"] or "").strip()[:120]
        if "rate" in data:
            try:
                atual["rate"] = max(0.6, min(1.6, float(data["rate"])))
            except Exception:
                pass
        if "pitch" in data:
            try:
                atual["pitch"] = max(0.6, min(1.4, float(data["pitch"])))
            except Exception:
                pass
        if "auto_falar" in data:
            atual["auto_falar"] = bool(data["auto_falar"])

        if _ap_voz and hasattr(_ap_voz, "salvar_aprendizado"):
            import json as _json_voz
            _ap_voz.salvar_aprendizado("voz", "voz:config_ativa", _json_voz.dumps(atual, ensure_ascii=False))

        return jsonify({"ok": True, "config": atual}), 200

    @admin_bp.route("/health", methods=["GET"])
    def health():
        return jsonify({
            "status": "online" if ctx.ollama_online() else "ollama_offline",
            "tools": sorted(registry.tools.keys()),
            "commands": sorted(registry.commands.keys()),
            "autonomous_mode": ctx.autonomous["active"],
            "autonomous_agent": ctx.autonomous_agent.get_status(),
            "pending_approvals": len(registry.pending_approvals),
            "permission_policy": ctx.permission_policy.public_state(),
            "telemetry": ctx.telemetry.snapshot(),
            "memoria_unificada": bool(ctx.unified_memory),
            "motor_criatividade": bool(ctx.creativity_engine),
        })

    @admin_bp.route("/models", methods=["GET"])
    def list_local_models():
        try:
            models = available_ollama_models_fn()
        except ConnectionError as exc:
            return jsonify({"error": str(exc)}), 503
        return jsonify({
            "models": models,
            "selected": ctx.generation_settings["model"],
        })

    @admin_bp.route("/settings/generation", methods=["GET"])
    def get_generation_settings():
        with generation_settings_lock:
            settings = dict(ctx.generation_settings)
        locked = [
            setting for environment_key, setting in (
                ("KAEL_MODEL", "model"),
                ("KAEL_TEMPERATURE", "temperature"),
                ("KAEL_MAX_TOKENS", "max_tokens"),
                ("KAEL_THINK", "think"),
            )
            if environment_key in os.environ
        ]
        return jsonify({
            "settings": settings,
            "locked": locked,
            "limits": {
                "temperature": {"min": 0, "max": 2, "step": 0.1},
                "max_tokens": {"min": 64, "max": 8192, "step": 64},
            },
        })

    @admin_bp.route("/settings/generation", methods=["POST"])
    def update_generation_settings():
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or not data:
            return jsonify({"error": "Informe ao menos uma configuração de geração."}), 400
        with generation_settings_lock:
            candidate = dict(ctx.generation_settings)
            locked = {
                setting for environment_key, setting in (
                    ("KAEL_MODEL", "model"),
                    ("KAEL_TEMPERATURE", "temperature"),
                    ("KAEL_MAX_TOKENS", "max_tokens"),
                    ("KAEL_THINK", "think"),
                )
                if environment_key in os.environ
            }
            if any(data[key] != candidate[key] for key in locked if key in data):
                return jsonify({
                    "error": "Uma ou mais configurações são controladas por variáveis de ambiente.",
                    "locked": sorted(locked),
                }), 400
            models = None
            if "model" in data and data["model"] != candidate["model"]:
                try:
                    models = available_ollama_models_fn()
                except ConnectionError as exc:
                    return jsonify({"error": str(exc)}), 503
            candidate.update(data)
            try:
                validated = validate_generation_settings_fn(candidate, models)
            except ValueError as exc:
                return jsonify({"error": str(exc)}), 400
            try:
                save_generation_settings_fn(validated)
            except OSError as exc:
                print(f"[CONFIG] Falha ao salvar configurações de geração: {exc}")
                return jsonify({"error": "Não foi possível salvar as configurações locais."}), 500
            ctx.generation_settings = validated
            ctx.model_name = validated["model"]
        return jsonify({"settings": validated})

    @admin_bp.route("/settings/autonomy", methods=["GET"])
    def get_autonomy_settings():
        return jsonify(ctx.permission_policy.public_state())

    @admin_bp.route("/settings/autonomy", methods=["POST"])
    def update_autonomy_settings():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"error": "O corpo da solicitação deve ser um objeto JSON."}), 400
        mode = data.get("mode")
        try:
            ctx.permission_policy.set_mode(mode)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        except OSError as exc:
            print(f"[PERMISSAO] Falha ao persistir o nível de autorização: {exc}")
            return jsonify({"error": "Não foi possível salvar o nível de autorização localmente."}), 500
        return jsonify(ctx.permission_policy.public_state())

    @admin_bp.route("/filesystem/folders", methods=["GET"])
    def list_trusted_folders():
        state = ctx.permission_policy.public_state()
        return jsonify({"folders": state["trusted_folders"]})

    @admin_bp.route("/filesystem/folders/authorize", methods=["POST"])
    def authorize_file_folder():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"error": "Informe o caminho da pasta."}), 400
        try:
            folder = ctx.permission_policy.validate_trusted_folder(data.get("path"))
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        if ctx.permission_policy.is_trusted_directory(folder):
            return jsonify({"status": "already_authorized", "folder": folder})

        permission = registry.create_approval(
            title="Autorizar pasta local",
            summary=f"Permitir acesso aos arquivos diretamente nesta pasta: {folder}",
            details=(
                "A autorização vale para leitura e escrita controladas no workspace. "
                "Você pode revogar a autorização a qualquer momento."
            ),
            action_type="auth_folder",
            payload={"folder": folder},
        )
        return jsonify({
            "status": "pending_approval",
            "approval_id": permission["id"],
            "folder": folder,
        })

    @admin_bp.route("/approvals/pending", methods=["GET"])
    def list_pending_approvals():
        approvals = registry.list_pending_approvals()
        return jsonify({"pending": approvals})

    @admin_bp.route("/approvals/<approval_id>/resolve", methods=["POST"])
    def resolve_approval(approval_id):
        data = request.get_json(silent=True) or {}
        accept = bool(data.get("accept", False))
        result = registry.resolve_approval(approval_id, accept)
        if not result:
            return jsonify({"error": "Solicitação não encontrada ou já resolvida."}), 404
        return jsonify({"status": "resolved", "approval": result})

    @admin_bp.route("/kael-perm/request", methods=["POST"])
    def kael_perm_request():
        data = request.get_json(silent=True) or {}
        acao = str(data.get("acao") or "Confirmar ação do Kael").strip()
        alvo = str(data.get("alvo") or str(ctx.project_path)).strip()
        detalhes = str(data.get("detalhes") or "").strip()
        if callable(solicitar_permissao_fn):
            item = solicitar_permissao_fn(acao, alvo, detalhes)
            return jsonify({"ok": True, "item": item}), 200
        return jsonify({"ok": False, "error": "permissoes_kael indisponível"}), 500

    @admin_bp.route("/kael-perm/pending", methods=["GET"])
    def kael_perm_pending():
        itens = []
        if callable(listar_pendentes_fn):
            for p in listar_pendentes_fn():
                itens.append({
                    "id": p.get("id"),
                    "acao": p.get("acao", "Confirmar ação do Kael"),
                    "alvo": p.get("alvo", ""),
                    "detalhes": p.get("detalhes", ""),
                    "source": "permissoes_kael",
                })
        try:
            for ap in registry.list_pending_approvals():
                itens.append({
                    "id": ap.get("id") or ap.get("request_id"),
                    "acao": ap.get("title") or ap.get("action_type") or "Aprovação pendente",
                    "alvo": ap.get("summary") or "",
                    "detalhes": ap.get("details") or "",
                    "source": "tool_registry",
                })
        except Exception:
            pass
        return jsonify({"pending": itens}), 200

    @admin_bp.route("/kael-perm/resolve", methods=["POST"])
    def kael_perm_resolve():
        data = request.get_json(silent=True) or {}
        perm_id = str(data.get("id") or "").strip()
        aceitar = bool(data.get("accept", False))
        resolvido = None
        if callable(resolver_permissao_fn) and perm_id:
            resolvido = resolver_permissao_fn(perm_id, aceitar)

        reg_resultado = None
        if perm_id and hasattr(registry, "resolve_approval"):
            try:
                reg_res = registry.resolve_approval(perm_id, aceitar)
                if isinstance(reg_res, dict) and reg_res.get("status") not in ("expired", "error"):
                    reg_resultado = reg_res
            except Exception as exc:
                reg_resultado = {"status": "error", "response": str(exc)}

        if not resolvido and not reg_resultado:
            return jsonify({"ok": False, "error": "Permissão não encontrada ou já resolvida."}), 404

        return jsonify({
            "ok": True,
            "accepted": aceitar,
            "resolved": resolvido,
            "registry_result": reg_resultado,
        }), 200

    @admin_bp.route("/sandbox/rodar", methods=["POST", "GET"])
    def sandbox_rodar():
        runner = base_dir / "sandbox_testes" / "executar_testes.py"
        if not runner.is_file():
            return jsonify({"ok": False, "saida": "executar_testes.py não encontrado."}), 404
        proc = subprocess.run([sys.executable, str(runner)], capture_output=True, text=True, timeout=25)
        saida = (proc.stdout + "\n" + proc.stderr).strip()
        return jsonify({"ok": proc.returncode == 0, "saida": saida}), 200

    @admin_bp.route("/sandbox/arquivos", methods=["GET"])
    def sandbox_arquivos():
        raiz_kael = base_dir
        raiz_ecos = Path.home() / "Projetos" / "Ecos_de_Aethelgard"
        kael_list = sorted([p.name + ("/" if p.is_dir() else "") for p in raiz_kael.iterdir()]) if raiz_kael.exists() else []
        ecos_list = sorted([p.name + ("/" if p.is_dir() else "") for p in raiz_ecos.iterdir()]) if raiz_ecos.exists() else []
        return jsonify({"ok": True, "kael": kael_list, "ecos": ecos_list}), 200

    app.register_blueprint(admin_bp)
