#!/usr/bin/env python3
"""Local-only development server; its sample campaign contains zero statistics."""
import argparse
import getpass
import secrets
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from werkzeug.security import generate_password_hash
from server.billboard.app import create_app
from server.billboard import db, domain


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir',type=Path,default=Path('/tmp/kuantum-billboard-dev'))
    parser.add_argument('--port',type=int,default=8090)
    args=parser.parse_args()
    app=create_app(dict(SECRET_KEY=secrets.token_hex(32),TRACKING_SECRET=secrets.token_hex(32),
                       DATABASE=str(args.data_dir/'billboard.sqlite3'),
                       UPLOAD_FOLDER=str(args.data_dir/'uploads'),SESSION_COOKIE_SECURE=False))
    db.migrate(app.config['DATABASE'])
    with db.transaction(app.config['DATABASE']) as connection:
        domain.seed(connection)
        if not connection.execute('SELECT 1 FROM users').fetchone():
            password=getpass.getpass('Yerel yönetici parolası (en az 14 karakter): ')
            if len(password)<14:
                raise SystemExit('Parola en az 14 karakter olmalı.')
            connection.execute('INSERT INTO users(username,password_hash,role) VALUES (?,?,?)',
                               ('admin',generate_password_hash(password,method='pbkdf2:sha256:1000000'),'admin'))
    print(f'Yerel panel: http://127.0.0.1:{args.port}/admin/ — Kullanıcı: admin',flush=True)
    app.run(host='127.0.0.1',port=args.port,debug=False,use_reloader=False)


if __name__=='__main__':
    main()
