#!/usr/bin/env python3
"""Consistent SQLite backup that excludes all pseudonymous request guards."""
import argparse
import os
import sqlite3
from pathlib import Path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database',type=Path)
    parser.add_argument('output',type=Path,help='New private backup path, outside public web root')
    args=parser.parse_args()
    args.output.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    # Refuse to overwrite backups; set permissions before writing any user/auth data.
    fd=os.open(args.output,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    os.close(fd)
    with sqlite3.connect(args.database.resolve().as_uri()+'?mode=ro',uri=True) as source:
        with sqlite3.connect(args.output) as target:
            source.backup(target)
            target.execute('DELETE FROM request_guards')
            target.commit()
            target.execute('VACUUM')
            if target.execute('PRAGMA integrity_check').fetchone()[0]!='ok':
                raise SystemExit('Backup integrity check failed.')
    print(f'Özel yedek hazır; geçici koruma anahtarları dahil edilmedi: {args.output}')


if __name__=='__main__':
    main()
