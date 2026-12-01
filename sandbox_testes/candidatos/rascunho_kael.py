import os
import sqlite3
import subprocess

BASE = os.path.expanduser('~/Kael_ia')
DB_PATH = os.path.join(BASE, 'data', 'kael_memory.db')

def main():
    print('=== DIAGNOSTICO KAEL (GERADO PELO KAEL) ===')
    print('Base existe:', os.path.isdir(BASE), '| SQLite existe:', os.path.isfile(DB_PATH))
    if os.path.isfile(DB_PATH):
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        print('Tabelas SQLite:', tables)
        for t in tables:
            cnt = cur.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]
            print(f'  - {t}: {cnt}')
        conn.close()
    out = subprocess.check_output(['ps', '-ef'], text=True, errors='replace')
    procs = [l for l in out.splitlines() if any(k in l for k in ('api_server.py', 'llama-server', 'kael_app.py'))]
    print('Processos Kael:', len(procs))
    for p in procs:
        print(' ', p[:140])

if __name__ == '__main__':
    main()
