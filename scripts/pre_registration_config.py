"""Public notice settings shared by the static build and the submission API."""
import hashlib
import html
import json


def load_config(root):
    return json.loads((root / 'site-src/pre-registration.json').read_text())


def notice_version(config):
    content = json.dumps(config, ensure_ascii=False, sort_keys=True).encode()
    return 'on-kayit-v1-' + hashlib.sha256(content).hexdigest()[:16]


def template_values(root):
    config = load_config(root)
    days = config.get('retention_days')
    return {
        'preregistration_email': html.escape(config['notification_email'], quote=True),
        'preregistration_controller': html.escape(config.get('controller_name') or 'Kurumun resmî veri sorumlusu unvanı henüz tamamlanmamıştır.'),
        'preregistration_retention': f'{days} gün' if isinstance(days, int) and days > 0 else 'Kurumun saklama ve silme süresi henüz belirlenmemiştir.',
        'preregistration_transfer': html.escape(config.get('transfer_description') or 'Barındırma, e-posta hizmetleri ve varsa yurt dışı aktarımının hukuki şartları kurum tarafından henüz doğrulanmamıştır.'),
        'preregistration_date': html.escape(config['notice_date']),
        'preregistration_version': notice_version(config),
    }
