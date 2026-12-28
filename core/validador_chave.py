import requests

_BASE_URLS = {
    'groq': 'https://api.groq.com/openai/v1',
    'mistral': 'https://api.mistral.ai/v1',
    'nvidia': 'https://integrate.api.nvidia.com/v1',
    'deepseek': 'https://api.deepseek.com/v1',
    'openai': 'https://api.openai.com/v1',
    'openrouter': 'https://openrouter.ai/api/v1',
}

def validar_chave(provedor, chave):
    """Retorna (ok: bool, status: str).
    ok=False apenas para rejeicao explicita (401/403/400). Timeout aceita salvar."""
    try:
        if provedor == 'gemini':
            url = 'https://generativelanguage.googleapis.com/v1beta/models?key=' + chave
            r = requests.get(url, timeout=8)
            if r.status_code == 200:
                return True, 'validada'
            if r.status_code in (400, 401, 403):
                return False, 'rejeitada (HTTP %d)' % r.status_code
            return True, 'nao validada (HTTP %d)' % r.status_code
        base = _BASE_URLS.get(provedor)
        if not base:
            return True, 'sem validador'
        r = requests.get(base + '/models', headers={'Authorization': 'Bearer ' + chave}, timeout=8)
        if r.status_code == 200:
            return True, 'validada'
        if r.status_code in (401, 403):
            return False, 'rejeitada (HTTP %d)' % r.status_code
        return True, 'nao validada (HTTP %d)' % r.status_code
    except requests.exceptions.Timeout:
        return True, 'nao validada (timeout)'
    except Exception as e:
        return True, 'nao validada (' + type(e).__name__ + ')'
