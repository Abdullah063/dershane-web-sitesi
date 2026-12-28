"""Validation, destinations and the initial campaign. All dates use Istanbul."""
import re
import posixpath
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit, urlencode
from zoneinfo import ZoneInfo

TZ = ZoneInfo('Europe/Istanbul')
CATEGORIES = ('Billboard', 'Instagram', 'Facebook', 'Broşür', 'Afiş', 'Kartvizit', 'Diğer')
DEFAULT_PHONE = '905542182626'
DEFAULT_MESSAGE = 'Merhaba, 6 kişilik sınıflarınız hakkında bilgi almak istiyorum.'
CODE = re.compile(r'[A-Z0-9][A-Z0-9_-]{1,31}\Z')


def now():
    return datetime.now(TZ)


def safe_url(value, hosts, own_host=None):
    if not value:
        return ''
    if len(value) > 2000 or any(ord(c) < 33 or ord(c) == 127 for c in value) or '\\' in value:
        raise ValueError('Geçersiz hedef bağlantı.')
    parts = urlsplit(value)
    if (parts.scheme != 'https' or parts.hostname not in hosts or parts.username or
            parts.password or parts.port not in (None, 443) or parts.fragment):
        raise ValueError('Hedef HTTPS olmalı ve sunucudaki izinli alan adlarından birini kullanmalı.')
    from urllib.parse import unquote
    path = posixpath.normpath('/' + unquote(parts.path).lstrip('/')).lower()
    if parts.hostname == own_host and (path.startswith(('/q', '/admin', '/api', '/reklam-assets')) or '%' in path):
        raise ValueError('Kısa bağlantıya veya yönetim paneline yönlendirme yapılamaz.')
    if parts.hostname == 'wa.me' and not re.fullmatch(r'/[1-9][0-9]{7,14}', parts.path):
        raise ValueError('WhatsApp hedefinde geçerli bir telefon numarası olmalı.')
    return value


def date_field(value):
    if value:
        date.fromisoformat(value)
    return value


def validate_ad(form, config):
    result = {}
    for key in ('name', 'location', 'street', 'neighborhood', 'map_url', 'phone', 'message',
                'target_url', 'fallback_url', 'starts_on', 'ends_on', 'notes'):
        result[key] = form.get(key, '').strip()
        limit = 4000 if key in ('message', 'notes') else 2000 if key.endswith('url') else 160
        if len(result[key]) > limit:
            raise ValueError('Alan uzunluğu sınırı aşıldı: ' + key)
    if not result['name']:
        raise ValueError('Reklam adı gerekli.')
    result['phone'] = re.sub(r'[ +()-]', '', result['phone'])
    if not re.fullmatch(r'[1-9][0-9]{7,14}', result['phone']):
        raise ValueError('Telefon ülke koduyla 8–15 rakam içermeli.')
    if form.get('category') not in CATEGORIES:
        raise ValueError('Geçersiz kategori.')
    result['category'] = form['category']
    result['campaign_id'] = int(form['campaign_id']) if form.get('campaign_id') else None
    for key in ('starts_on', 'ends_on'):
        date_field(result[key])
    if result['starts_on'] and result['ends_on'] and result['starts_on'] > result['ends_on']:
        raise ValueError('Bitiş tarihi başlangıçtan önce olamaz.')
    for key in ('target_url', 'fallback_url'):
        safe_url(result[key], config['ALLOWED_TARGET_HOSTS'], config['OWN_HOST'])
    if result['map_url']:
        safe_url(result['map_url'], {'maps.google.com', 'www.google.com', 'maps.app.goo.gl', 'goo.gl'})
    try:
        cost = Decimal(form.get('cost', '0').replace(',', '.'))
        if not cost.is_finite() or cost < 0 or cost > 1_000_000_000 or cost.as_tuple().exponent < -2:
            raise ValueError('Maliyet sıfır veya pozitif olmalı, en fazla iki ondalık içermeli.')
        result['cost_cents'] = int(cost * 100)
    except InvalidOperation as error:
        raise ValueError('Geçersiz maliyet.') from error
    for key in ('active', 'append_code'):
        result[key] = int(form.get(key) == '1')
    return result


def is_active(ad, today=None):
    today = today or now().date().isoformat()
    return (ad['active'] and not ad['archived'] and
            (not ad['starts_on'] or ad['starts_on'] <= today) and
            (not ad['ends_on'] or ad['ends_on'] >= today))


def destination(ad, fallback, config):
    if not is_active(ad):
        target = ad['fallback_url'] or fallback
    elif ad['target_url']:
        target = ad['target_url']
    else:
        text = ad['message']
        if ad['append_code']:
            text = text.rstrip() + ' (' + ad['code'] + ')'
        target = 'https://wa.me/' + ad['phone'] + '?' + urlencode({'text': text})
    return safe_url(target, config['ALLOWED_TARGET_HOSTS'], config['OWN_HOST'])


def seed(connection):
    timestamp = now().isoformat()
    with connection:
        connection.execute('INSERT OR IGNORE INTO campaigns(name) VALUES (?)',
                           ('Eskişehir Billboard Kampanyası 2027',))
        campaign_id = connection.execute('SELECT id FROM campaigns WHERE name=?',
                                        ('Eskişehir Billboard Kampanyası 2027',)).fetchone()[0]
        for number in range(1, 12):
            code = f'BB{number:02}'
            message = {2: 'Merhaba, sömestr kampınız hakkında bilgi almak istiyorum.',
                       3: 'Merhaba, mobil uygulamanız ve veli takip sisteminiz hakkında bilgi almak istiyorum.'}.get(number, DEFAULT_MESSAGE)
            connection.execute('''INSERT OR IGNORE INTO ads
                (code,name,campaign_id,category,phone,message,created_at,updated_at)
                VALUES (?,?,?,'Billboard',?,?,?,?)''',
                (code, f'Eskişehir Billboard {number:02}', campaign_id, DEFAULT_PHONE, message, timestamp, timestamp))
