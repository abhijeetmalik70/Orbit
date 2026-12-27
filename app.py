"""Start with python3 app.py. No third-party packages required."""
import json
import os
import sqlite3
import threading
import webbrowser
from contextlib import closing
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from assistant import chat, items, models

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get('ORBIT_HOME', Path.home() / '.orbit-personal'))
PORT = int(os.environ.get('ORBIT_PORT', '8765'))
ADDRESS = f'127.0.0.1:{PORT}'


def connect():
    db = sqlite3.connect(DATA / 'workspace.sqlite', timeout=10)
    db.row_factory = sqlite3.Row
    return db


def initialize():
    DATA.mkdir(mode=0o700, parents=True, exist_ok=True)
    with closing(connect()) as db, db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS items(
              id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT, body TEXT,
              due TEXT DEFAULT '', done INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS messages(
              id INTEGER PRIMARY KEY AUTOINCREMENT, role TEXT, body TEXT, source TEXT);
            CREATE TABLE IF NOT EXISTS settings(
              id INTEGER PRIMARY KEY, name TEXT, model TEXT);
            INSERT OR IGNORE INTO settings VALUES (1,'Abhijeet','');
        """)


def settings(db):
    return dict(db.execute('SELECT name, model FROM settings WHERE id=1').fetchone())


def state(db):
    return dict(items=items(db), settings=settings(db), today=str(date.today()),
                messages=[dict(r) for r in db.execute(
                    'SELECT * FROM messages ORDER BY id DESC LIMIT 100')][::-1])


def field(data, name, limit):
    value = data.get(name)
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= limit:
        raise ValueError(f'Enter between 1 and {limit} characters for {name}.')
    return value.strip()


def update(db, data):
    action = data.get('action')
    key = data.get('id')
    if key is not None and (type(key) != int or key < 1 or key > 2**63-1):
        raise ValueError('Invalid item.')
    if action == 'chat':
        text = field(data, 'text', 4000)
        answer, source = chat(db, text, settings(db))
        db.executemany('INSERT INTO messages(role,body,source) VALUES (?,?,?)',
                       [('user', text, 'User'), ('assistant', answer, source)])
    elif action == 'save':
        kind = data.get('kind')
        if kind not in ('task','note','memory'):
            raise ValueError('Choose an item type.')
        body = field(data, 'body', 10000)
        due = data.get('due') if kind == 'task' else ''
        if due:
            due = date.fromisoformat(due).isoformat()
        if key is None:
            db.execute('INSERT INTO items(kind,body,due) VALUES(?,?,?)', (kind, body, due or ''))
        else:
            db.execute('UPDATE items SET body=?,due=? WHERE id=? AND kind=?', (body, due or '', key, kind))
    elif action == 'toggle':
        db.execute("UPDATE items SET done=1-done WHERE id=? AND kind='task'", (key,))
    elif action == 'delete':
        db.execute('DELETE FROM items WHERE id=?', (key,))
    elif action == 'clear':
        db.execute('DELETE FROM messages')
    elif action == 'settings':
        name = field(data, 'name', 50)
        model = data.get('model','')
        if model and model != settings(db)['model'] and model not in models():
            raise ValueError('Model unavailable. Check that Ollama is running.')
        db.execute('UPDATE settings SET name=?,model=? WHERE id=1', (name,model))
    else:
        raise ValueError('Unknown action.')


class Handler(BaseHTTPRequestHandler):
    def send(self, value, status=200, mime='application/json'):
        raw = value if isinstance(value,bytes) else json.dumps(value).encode()
        self.send_response(status)
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.send_header('Content-Length', str(len(raw)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        self.end_headers()
        self.wfile.write(raw)

    def valid(self):
        return (self.headers.get('Host') == ADDRESS and
                self.headers.get('Origin', 'http://'+ADDRESS) == 'http://'+ADDRESS and
                self.headers.get('Sec-Fetch-Site') in (None, 'same-origin', 'none'))

    def do_GET(self):
        if not self.valid():
            return self.send({},403)
        path = urlsplit(self.path).path
        if path == '/api/state':
            with closing(connect()) as db:
                return self.send(state(db))
        if path == '/api/models':
            return self.send(models())
        assets = {'/':('index.html','text/html'), '/app.js':('app.js','text/javascript'),
                  '/orb.js':('orb.js','text/javascript'), '/style.css':('style.css','text/css')}
        if path not in assets:
            return self.send({},404)
        name, mime = assets[path]
        self.send((ROOT/'ui'/name).read_bytes(), mime=mime)

    def do_POST(self):
        if not self.valid() or self.path != '/api' or self.headers.get_content_type() != 'application/json':
            return self.send({},403)
        try:
            size = int(self.headers.get('Content-Length','0'))
            if not 0 < size <= 100000:
                raise ValueError('Request too large.')
            data = json.loads(self.rfile.read(size))
            if not isinstance(data,dict):
                raise ValueError('Invalid input.')
            with closing(connect()) as db, db:
                update(db, data)
                result = state(db)
            self.send(result)
        except (ValueError,TypeError) as error:
            self.send(dict(error=str(error)),400)
        except sqlite3.Error:
            self.send(dict(error='Could not save your change. Check disk space and try again.'),500)


if __name__ == '__main__':
    initialize()
    with ThreadingHTTPServer(('127.0.0.1', PORT), Handler) as server:
        print('Orbit is ready at http://'+ADDRESS+'   •   Press Ctrl+C to stop.',flush=True)
        if not os.environ.get('ORBIT_NO_BROWSER'):
            threading.Timer(.4, webbrowser.open, ['http://'+ADDRESS]).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
