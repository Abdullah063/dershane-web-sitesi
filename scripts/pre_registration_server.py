#!/usr/bin/env python3
"""Same-origin pre-registration API. Secrets are read only from the environment."""
import argparse
from collections import deque
from dataclasses import dataclass
from email.message import EmailMessage
import hashlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import smtplib
import ssl
import threading
import time
import unicodedata

from pre_registration_config import load_config, notice_version

ROOT = Path(__file__).resolve().parents[1]
RECIPIENT = 'kuantumsayisalakademi@gmail.com'
EMAIL = re.compile(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?\.[A-Za-z]{2,63}")


@dataclass
class Settings:
    enabled: bool = False
    legal_approved: bool = False
    notice_published: bool = False
    controller_name: str = ''
    retention_days: int = 0
    transfer_description: str = ''
    origin: str = 'https://kuantumsayisalakademi.com'
    notice_version: str = ''
    recipient: str = RECIPIENT
    smtp_host: str = ''
    smtp_port: int = 465
    smtp_user: str = ''
    smtp_password: str = ''
    smtp_from: str = ''
    trusted_proxy: str = ''

    @property
    def ready(self):
        return bool(self.enabled is True and self.legal_approved is True and self.notice_published is True and self.controller_name.strip()
                    and type(self.retention_days) is int and self.retention_days > 0 and self.transfer_description.strip()
                    and self.smtp_host and self.smtp_user and self.smtp_password and EMAIL.fullmatch(self.smtp_from)
                    and self.smtp_port in (465, 587) and self.recipient == RECIPIENT)

    @classmethod
    def from_environment(cls, root, env=None):
        env = os.environ if env is None else env
        config = load_config(root)
        published = root / 'on-kayit/aydinlatma/index.html'
        notice = published.read_text() if published.is_file() else ''
        return cls(enabled=config['enabled'], legal_approved=config['legal_approved'],
                   notice_published='data-notice-state="approved"' in notice and notice_version(config) in notice,
                   controller_name=config['controller_name'], retention_days=config['retention_days'],
                   transfer_description=config['transfer_description'], notice_version=notice_version(config),
                   recipient=config['notification_email'],
                   smtp_host=env.get('ON_KAYIT_SMTP_HOST', ''), smtp_port=int(env.get('ON_KAYIT_SMTP_PORT', '465')),
                   smtp_user=env.get('ON_KAYIT_SMTP_USER', ''), smtp_password=env.get('ON_KAYIT_SMTP_PASSWORD', ''),
                   smtp_from=env.get('ON_KAYIT_SMTP_FROM', ''), trusted_proxy=env.get('ON_KAYIT_TRUSTED_PROXY', ''))


def validate_submission(payload, version):
    fields = {'full_name', 'phone', 'email', 'privacy_ack', 'adult_ack', 'notice_version', 'website'}
    if not isinstance(payload, dict) or set(payload) != fields:
        raise ValueError('invalid_fields')
    if any(not isinstance(payload[field], str) for field in fields - {'privacy_ack', 'adult_ack'}):
        raise ValueError('invalid_fields')
    if payload['privacy_ack'] is not True or payload['adult_ack'] is not True or payload['website']:
        raise ValueError('acknowledgement_required')
    if payload['notice_version'] != version:
        raise ValueError('notice_changed')
    name = unicodedata.normalize('NFC', payload['full_name']).strip()
    if not 2 <= len(name) <= 100 or not any(c.isalpha() for c in name):
        raise ValueError('invalid_name')
    if any(not (c.isalpha() or unicodedata.category(c).startswith('M') or c in " '-.’") for c in name):
        raise ValueError('invalid_name')
    raw_phone = payload['phone'].strip()
    if len(raw_phone) > 30 or not re.fullmatch(r'[0-9+() .-]+', raw_phone):
        raise ValueError('invalid_phone')
    phone = re.sub(r'[^0-9]', '', raw_phone)
    if phone.startswith('0090'):
        phone = phone[4:]
    elif phone.startswith('90') and len(phone) == 12:
        phone = phone[2:]
    elif phone.startswith('0') and len(phone) == 11:
        phone = phone[1:]
    if not re.fullmatch(r'[2-5][0-9]{9}', phone):
        raise ValueError('invalid_phone')
    email = payload['email'].strip()
    if email and (len(email) > 254 or not EMAIL.fullmatch(email)):
        raise ValueError('invalid_email')
    return {'full_name': name, 'phone': '+90' + phone, 'email': email, 'notice_version': version}


class Application:
    def __init__(self, settings, sender=None):
        self.settings = settings
        self.sender = sender or self.send_email
        self.events = {}
        self.global_events = deque()
        self.lock = threading.Lock()
        self.salt = secrets.token_bytes(32)

    def allow(self, client):
        now = time.monotonic()
        key = hashlib.sha256(self.salt + client.encode()).digest()
        with self.lock:
            self.events = {k: deque(t for t in times if now - t < 3600)
                           for k, times in self.events.items() if times and now - times[-1] < 3600}
            while self.global_events and now - self.global_events[0] >= 3600:
                self.global_events.popleft()
            times = self.events.get(key, deque())
            if len(self.global_events) >= 40 or len(times) >= 5 or (times and now - times[-1] < 60):
                return False
            times.append(now)
            self.events[key] = times
            self.global_events.append(now)
            return True

    def handle(self, method, path, headers, body, client):
        if path == '/api/on-kayit/status' and method == 'GET':
            return 200, {'ready': self.settings.ready, 'notice_version': self.settings.notice_version}
        if path != '/api/on-kayit':
            return 404, {'error': 'not_found'}
        if method != 'POST':
            return 405, {'error': 'method_not_allowed'}
        if not self.settings.ready:
            return 503, {'error': 'temporarily_unavailable'}
        headers = {key.lower(): value for key, value in headers.items()}
        if headers.get('origin') != self.settings.origin:
            return 403, {'error': 'origin_not_allowed'}
        if headers.get('content-type', '').split(';')[0].strip().lower() != 'application/json':
            return 415, {'error': 'json_required'}
        if len(body) > 4096:
            return 413, {'error': 'request_too_large'}
        try:
            data = validate_submission(json.loads(body), self.settings.notice_version)
        except (ValueError, UnicodeError) as error:
            code = str(error) if str(error) in {'invalid_fields', 'invalid_name', 'invalid_phone', 'invalid_email',
                                               'acknowledgement_required', 'notice_changed'} else 'invalid_request'
            return (409 if code == 'notice_changed' else 400), {'error': code}
        if not self.allow(client):
            return 429, {'error': 'too_many_requests'}
        receipt = 'ON-' + secrets.token_hex(6).upper()
        try:
            self.sender(data, receipt)
        except (OSError, smtplib.SMTPException):
            return 502, {'error': 'delivery_failed'}
        return 200, {'accepted': True, 'receipt_id': receipt}

    def send_email(self, data, receipt):
        settings = self.settings
        message = EmailMessage()
        message['From'] = settings.smtp_from
        message['To'] = settings.recipient
        message['Subject'] = f'Kuantum ön kayıt / iletişim talebi — {receipt}'
        if data['email']:
            message['Reply-To'] = data['email']
        message.set_content(
            f"ÖN KAYIT / İLETİŞİM TALEBİ\n\nBaşvuran: {data['full_name']}\nTelefon: {data['phone']}\n"
            f"E-posta: {data['email'] or 'Belirtilmedi'}\nTalep no: {receipt}\n"
            f"Aydınlatma sürümü: {data['notice_version']}\nAydınlatma okundu: Evet\n"
            "Başvuran yetişkin / veli / yasal temsilci beyanı: Evet\n\n"
            "Bu talep kesin kayıt, sözleşme veya ödeme oluşturmaz. Bilgiler yalnızca başvuruyla ilgili geri dönüş için kullanılmalıdır."
        )
        context = ssl.create_default_context()
        connection = (smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=15, context=context)
                      if settings.smtp_port == 465 else smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15))
        with connection as smtp:
            if settings.smtp_port == 587:
                smtp.starttls(context=context)
            smtp.login(settings.smtp_user, settings.smtp_password)
            rejected = smtp.send_message(message, from_addr=settings.smtp_from, to_addrs=[settings.recipient])
            if rejected:
                raise smtplib.SMTPRecipientsRefused(rejected)


def make_handler(application, with_site=False):
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(ROOT), **kwargs)

        def do_GET(self):
            if self.path == '/api/on-kayit/status':
                self.respond(*application.handle('GET', self.path, self.headers, b'', self.client_address[0]))
            elif with_site and not self.path.startswith('/api/'):
                super().do_GET()
            else:
                self.respond(404, {'error': 'not_found'})

        def do_POST(self):
            self.connection.settimeout(10)
            try:
                length = int(self.headers.get('Content-Length', '-1'))
            except ValueError:
                length = -1
            if not 0 <= length <= 4096 or self.headers.get('Transfer-Encoding'):
                self.close_connection = True
                self.respond(413, {'error': 'request_too_large'})
                return
            client = self.client_address[0]
            if application.settings.trusted_proxy == client:
                try:
                    client = str(ipaddress.ip_address(self.headers.get('X-Real-IP', '')))
                except ValueError:
                    self.respond(400, {'error': 'invalid_request'})
                    return
            try:
                body = self.rfile.read(length)
            except OSError:
                self.close_connection = True
                self.respond(408, {'error': 'request_timeout'})
                return
            self.respond(*application.handle('POST', self.path, self.headers, body, client))

        def respond(self, status, payload):
            data = json.dumps(payload, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Referrer-Policy', 'no-referrer')
            if status == 429:
                self.send_header('Retry-After', '60')
            try:
                self.end_headers()
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError):
                self.close_connection = True

        def log_message(self, *args):
            # Do not emit client addresses, submitted values or delivery credentials.
            pass
    return Handler


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8092)
    parser.add_argument('--with-site', action='store_true', help='Loopback-only local preview, including static site files')
    args = parser.parse_args()
    application = Application(Settings.from_environment(ROOT))
    print(f'Ön kayıt API: http://127.0.0.1:{args.port} — başvuru kabulü: {"açık" if application.settings.ready else "kapalı"}', flush=True)
    ThreadingHTTPServer(('127.0.0.1', args.port), make_handler(application, args.with_site)).serve_forever()
