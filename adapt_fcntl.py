from pathlib import Path
import re

def adaptar_fcntl(arquivo):
    f = Path(arquivo)
    if not f.exists():
        print(f'SKIP: {arquivo} não existe')
        return
    t = f.read_text(encoding='utf-8')
    
    # Substituir 'import fcntl' por import condicional + helper
    old_import = 'import fcntl'
    new_import = '''import sys
try:
    import fcntl
    HAS_FCNTL = True
except ImportError:
    HAS_FCNTL = False
    from filelock import FileLock

def _safe_flock(file_obj, mode):
    """Lock compatível Windows/Unix."""
    if HAS_FCNTL:
        fcntl.flock(file_obj.fileno(), mode)
    else:
        lock = FileLock(str(file_obj.name) + ".lock")
        if mode in (fcntl.LOCK_SH, fcntl.LOCK_EX) if HAS_FCNTL else True:
            lock.acquire()
        else:
            lock.release()

# Constantes compat
if not HAS_FCNTL:
    class _FakeFcntl:
        LOCK_SH = 1
        LOCK_EX = 2
        LOCK_UN = 8
    fcntl = _FakeFcntl()'''
    
    if old_import in t:
        t = t.replace(old_import, new_import, 1)
        print(f'OK: {arquivo} - import adaptado')
    
    # Substituir chamadas fcntl.flock por _safe_flock
    t = re.sub(
        r'fcntl\.flock\(([^,]+),\s*fcntl\.(LOCK_\w+)\)',
        r'_safe_flock(\1, fcntl.\2)',
        t
    )
    
    f.write_text(t, encoding='utf-8')
    print(f'OK: {arquivo} - flock adaptado')

adaptar_fcntl('core/creativity_engine.py')
adaptar_fcntl('core/notificador.py')
print('Adaptação concluída!')
