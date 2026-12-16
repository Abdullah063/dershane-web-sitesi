"""Public Google Forms link and notice settings used by the static build."""
import html
import json
import re


def load_config(root):
    config = json.loads((root / 'site-src/pre-registration.json').read_text())
    if config.get('provider') != 'google_forms' or not re.fullmatch(
            r'https://docs\.google\.com/forms/d/e/[A-Za-z0-9_-]+/viewform', config.get('google_form_url', '')):
        raise ValueError('Use the published Google Forms responder URL; never an edit or spreadsheet link.')
    return config


def template_values(root):
    config = load_config(root)
    return {
        'preregistration_email': html.escape(config['contact_email'], quote=True),
        'preregistration_contact_name': html.escape(config['contact_name']),
        'preregistration_contact_title': html.escape(config['contact_title']),
        'preregistration_date': html.escape(config['notice_date']),
        'preregistration_form_url': html.escape(config['google_form_url'], quote=True),
        'preregistration_embed_url': html.escape(config['google_form_url'] + '?embedded=true', quote=True),
    }
