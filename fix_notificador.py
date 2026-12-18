from pathlib import Path

f = Path('core/notificador.py')
t = f.read_text(encoding='utf-8')

# Remover qualquer tentativa quebrada de import fcntl e substituir por bloco limpo
import re
# Remove linhas de 'import fcntl' ou 'try: import fcntl' quebrados
t = re.sub(r'try:\s*import fcntl\s*HAS_FCNTL = True\s*except ImportError:.*?fcntl = _FakeFcntl\(\)', '', t, flags=re.DOTALL)
t = t.replace('import fcntl', '')

# Inserir o bloco compatível no topo (após os imports existentes)
bloco_compat = '''
import sys
try:
    import fcntl
    HAS_FCNTL = True
except ImportError:
    HAS_FCNTL = False
    from filelock import FileLock
    class _FakeFcntl:
        LOCK_SH = 1
        LOCK_EX = 2
        LOCK_UN = 8
    fcntl = _FakeFcntl()

def _safe_flock(file_obj, mode):
    if HAS_FCNTL:
        fcntl.flock(file_obj.fileno(), mode)
    else:
        lock = FileLock(str(file_obj.name) + ".lock")
        if mode in (fcntl.LOCK_SH, fcntl.LOCK_EX):
            lock.acquire()
        else:
            lock.release()
'''

# Inserir após o primeiro bloco de imports
idx = t.find('\n\n')
if idx > 0:
    t = t[:idx] + bloco_compat + t[idx:]

# Substituir as chamadas
t = t.replace('fcntl.flock(f.fileno(), fcntl.LOCK_SH)', '_safe_flock(f, fcntl.LOCK_SH)')
t = t.replace('fcntl.flock(f.fileno(), fcntl.LOCK_EX)', '_safe_flock(f, fcntl.LOCK_EX)')
t = t.replace('fcntl.flock(f.fileno(), fcntl.LOCK_UN)', '_safe_flock(f, fcntl.LOCK_UN)')

f.write_text(t, encoding='utf-8')
print('notificador.py corrigido!')
