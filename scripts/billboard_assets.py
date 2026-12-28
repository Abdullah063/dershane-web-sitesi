#!/usr/bin/env python3
"""Export actual DB records, or the explicitly requested initial BB01–BB11 set."""
import argparse
import json
import sqlite3
import sys
import zipfile
import io
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from server.billboard import db, domain, qr

BASE_URL = 'https://kuantumsayisalakademi.com'


def export(connection, output):
    ads=[dict(row) for row in connection.execute("SELECT * FROM ads WHERE code BETWEEN 'BB01' AND 'BB11' ORDER BY code")]
    if [ad['code'] for ad in ads] != [f'BB{i:02}' for i in range(1,12)]:
        raise ValueError('BB01–BB11 kayıtları eksiksiz bulunmalı.')
    content, links = qr.bundle(ads, BASE_URL)
    output.mkdir(parents=True,exist_ok=True)
    (output/'kuantum-billboard-qr.zip').write_bytes(content)
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        for name in archive.namelist():
            target = output/name
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(archive.read(name))
    config = dict(ALLOWED_TARGET_HOSTS={'kuantumsayisalakademi.com','wa.me'},OWN_HOST='kuantumsayisalakademi.com')
    fallback_row=connection.execute("SELECT value FROM settings WHERE key='fallback_url'").fetchone()
    fallback=fallback_row[0] if fallback_row else BASE_URL+'/iletisim/'
    manifest=dict(status='LIVE_VERIFICATION_REQUIRED',print_ready=False,base_url=BASE_URL,
                  generated_at=domain.now().isoformat(),billboard_cm=[350,200],quiet_zone_modules=4,
                  color='#0E2A3F',error_correction='Q',qr_vector_cm=[30,30],links=[])
    for ad in ads:
        # Export does not send requests or add opening/conversion rows.
        hosts=set(config['ALLOWED_TARGET_HOSTS'])
        import os
        hosts.update(h.strip() for h in os.environ.get('BILLBOARD_ALLOWED_HOSTS','').split(',') if h.strip())
        config['ALLOWED_TARGET_HOSTS']=hosts
        manifest['links'].append(dict(code=ad['code'],name=ad['name'],url=BASE_URL+'/q/'+ad['code'],
                                      expected_target=domain.destination(ad,fallback,config)))
    (output/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    print(f'{len(ads)} SVG + PNG + PDF, ZIP ve CSV üretildi: {output}. CANLI DOĞRULAMA BEKLİYOR.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--database',type=Path)
    group.add_argument('--initial',action='store_true',help='Only the initial campaign; does not create runtime database')
    parser.add_argument('--output',type=Path,default=ROOT/'exports/billboard')
    args=parser.parse_args()
    if args.initial:
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'initial.sqlite3'
            db.migrate(path)
            with db.transaction(path) as connection:
                domain.seed(connection)
                export(connection,args.output)
    else:
        with sqlite3.connect(args.database.resolve().as_uri()+'?mode=ro',uri=True) as connection:
            connection.row_factory=sqlite3.Row
            export(connection,args.output)


if __name__=='__main__':
    main()
