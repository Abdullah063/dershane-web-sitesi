"""Disposable local fixture for the real-browser checks. No production data."""
import sys
import tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from werkzeug.security import generate_password_hash
from werkzeug.serving import make_server
from server.billboard.app import create_app
from server.billboard import db, domain

with tempfile.TemporaryDirectory(prefix='kuantum-qr-ui-') as folder:
    app=create_app(dict(SECRET_KEY='local-browser-test-key-'+'x'*40,TRACKING_SECRET='local-browser-tracking-'+'x'*40,
                       SESSION_COOKIE_SECURE=False,DATABASE=str(Path(folder)/'test.sqlite3'),UPLOAD_FOLDER=str(Path(folder)/'uploads')))
    db.migrate(app.config['DATABASE'])
    with db.transaction(app.config['DATABASE']) as connection:
        domain.seed(connection)
        connection.execute('INSERT INTO users(username,password_hash,role) VALUES (?,?,?)',
                           ('qa-admin',generate_password_hash('local-browser-qa-password',method='pbkdf2:sha256:1000000'),'admin'))
    server=make_server('127.0.0.1',0,app)
    print(server.server_port,flush=True)
    server.serve_forever()
