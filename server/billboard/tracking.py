"""Aggregate counts with short-lived, daily rotating pseudonymous abuse guards."""
import hashlib
import hmac
import re
import time
from .db import connect, transaction
from .domain import now

BOT = re.compile(r'bot|crawler|spider|preview|facebookexternalhit|whatsapp|telegram|slack|discord|curl|wget|python|headless|lighthouse|monitor|uptime|scanner', re.I)


def fingerprint(secret, remote_addr, agent, day):
    return hmac.new(secret.encode(), f'{day}|{remote_addr}|{agent[:512]}'.encode(), hashlib.sha256).hexdigest()


def eligible(request):
    agent = request.headers.get('User-Agent', '')
    purpose = ' '.join(request.headers.get(key, '') for key in ('Purpose', 'Sec-Purpose', 'X-Purpose'))
    return (request.method == 'GET' and bool(agent) and not BOT.search(agent) and
            not re.search('prefetch|preview|prerender', purpose, re.I) and
            request.headers.get('Sec-Fetch-Dest', 'document') in ('', 'document') and
            'text/html' in request.headers.get('Accept', ''))


def record_opening(config, ad_id, request):
    """Never block a destination on tracking errors. Call after resolving destination."""
    current = now()
    stamp = int(time.time())
    token = fingerprint(config['TRACKING_SECRET'], request.remote_addr or '',
                        request.headers.get('User-Agent', ''), current.date().isoformat())
    connection = connect(config['DATABASE'], timeout=0.15)
    try:
        with connection:
            connection.execute('DELETE FROM request_guards WHERE expires < ?', (stamp,))
            # Per-ad suppression: at most one counted opening per fingerprint / ten minutes.
            inserted = connection.execute('''INSERT OR IGNORE INTO request_guards(bucket, token, expires)
                VALUES (?, ?, ?)''', (f'ad:{ad_id}', token, stamp + 600)).rowcount
            if not inserted:
                return
            # Across all ads: suppress more than 20 distinct-code requests per minute.
            bucket = f'public:{stamp // 60}'
            connection.execute('''INSERT INTO request_guards(bucket, token, expires) VALUES (?, ?, ?)
                ON CONFLICT(bucket,token) DO UPDATE SET hits=hits+1''', (bucket, token, stamp + 120))
            hits = connection.execute('SELECT hits FROM request_guards WHERE bucket=? AND token=?', (bucket, token)).fetchone()[0]
            if hits <= 20:
                connection.execute('''INSERT INTO openings(ad_id,hour,count) VALUES (?,?,1)
                    ON CONFLICT(ad_id,hour) DO UPDATE SET count=count+1''',
                    (ad_id, current.strftime('%Y-%m-%dT%H')))
    finally:
        connection.close()


def login_throttled(config, request, increment=False):
    stamp = int(time.time())
    token = fingerprint(config['TRACKING_SECRET'], request.remote_addr or '', '', now().date().isoformat())
    with transaction(config['DATABASE']) as connection:
        connection.execute('DELETE FROM request_guards WHERE expires < ?', (stamp,))
        bucket = f'login:{stamp // 900}'
        if increment:
            connection.execute('''INSERT INTO request_guards(bucket,token,expires) VALUES (?,?,?)
                ON CONFLICT(bucket,token) DO UPDATE SET hits=hits+1''', (bucket, token, stamp + 1800))
        row = connection.execute('SELECT hits FROM request_guards WHERE bucket=? AND token=?', (bucket, token)).fetchone()
        return bool(row and row[0] >= 10)
