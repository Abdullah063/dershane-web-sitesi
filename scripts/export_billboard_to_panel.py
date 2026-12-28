#!/usr/bin/env python3
"""Read-only legacy export for the shared Java advertising module. No accounts or visitor keys."""
import argparse
import base64
import hashlib
import io
import json
import os
import sqlite3
import uuid
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

ZONE = ZoneInfo('Europe/Istanbul')


def export(database, uploads=None):
    database=Path(database).resolve()
    uploads=Path(uploads or database.parent/'uploads').resolve()
    with sqlite3.connect(database.as_uri()+'?mode=ro',uri=True) as connection:
        connection.row_factory=sqlite3.Row
        # One consistent read snapshot even if the old app is still recording openings.
        connection.execute('BEGIN')
        records=list(connection.execute('SELECT * FROM ads ORDER BY code'))
        if not records:
            raise ValueError('Eski reklam kaydı yok.')
        first=min(row['created_at'] for row in records)
        source=hashlib.sha256(('kuantum-legacy-qr:'+first).encode()).hexdigest()
        campaigns=[]; campaign_ids={}
        for row in connection.execute('SELECT * FROM campaigns ORDER BY id'):
            identifier=str(uuid.uuid5(uuid.NAMESPACE_URL,source+':campaign:'+str(row['id'])))
            campaign_ids[row['id']]=identifier
            campaigns.append(dict(id=identifier,fields=dict(name=row['name'],startsOn=row['starts_on'] or None,endsOn=row['ends_on'] or None,notes=row['notes'],active=bool(row['active']))))
        ads=[]
        for row in records:
            fields=dict(code=row['code'],name=row['name'],campaignId=campaign_ids.get(row['campaign_id']),category=row['category'],location=row['location'],street=row['street'],neighborhood=row['neighborhood'],mapUrl=row['map_url'],phone=row['phone'],message=row['message'],appendCode=bool(row['append_code']),targetUrl=row['target_url'],fallbackUrl=row['fallback_url'],startsOn=row['starts_on'] or None,endsOn=row['ends_on'] or None,cost=row['cost_cents']/100,active=bool(row['active']),notes=row['notes'])
            openings=[]
            for h in connection.execute('SELECT hour,count FROM openings WHERE ad_id=? ORDER BY hour',(row['id'],)):
                hour=datetime.fromisoformat(h['hour'])
                if hour.tzinfo is None:hour=hour.replace(tzinfo=ZONE)
                openings.append(dict(hour=hour.isoformat(),count=h['count']))
            conversions=[dict(c) for c in connection.execute('SELECT day,messages,calls,meetings,registrations FROM conversions WHERE ad_id=? ORDER BY day',(row['id'],))]
            image=None
            if row['image']:
                path=(uploads/row['image']).resolve()
                if not path.is_relative_to(uploads) or not path.is_file():
                    raise ValueError('Billboard görseli bulunamadı; eksik aktarım yapılmadı: '+row['code'])
                from PIL import Image,ImageOps
                with Image.open(path) as photo:
                    clean=ImageOps.exif_transpose(photo).convert('RGB')
                    clean.thumbnail((2000,2000))
                    output=io.BytesIO();clean.save(output,format='JPEG',quality=90)
                    image=base64.b64encode(output.getvalue()).decode('ascii')
            ads.append(dict(fields=fields,archived=bool(row['archived']),openings=openings,conversions=conversions,imageBase64=image))
        fallback=connection.execute("SELECT value FROM settings WHERE key='fallback_url'").fetchone()
        return dict(sourceId=source,campaigns=campaigns,ads=ads,fallbackUrl=fallback[0] if fallback else 'https://kuantumsayisalakademi.com/iletisim/')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database',type=Path,required=True)
    parser.add_argument('--uploads',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    payload=export(args.database,args.uploads)
    args.output.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    temporary=args.output.with_name(args.output.name+'.tmp-'+uuid.uuid4().hex)
    fd=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as file:json.dump(payload,file,ensure_ascii=False,indent=2);file.write('\n')
        os.replace(temporary,args.output)
    finally:
        if temporary.exists():temporary.unlink()
    print(f'{len(payload["ads"])} reklam ve gerçek toplamlar hazır: {args.output}. Parola, IP ve koruma anahtarları aktarılmadı.')


if __name__=='__main__':main()
