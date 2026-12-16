"""Integration checks for the static Google Forms handoff; no real submissions."""
import json
from pathlib import Path
import tempfile
import unittest

from build_site import ROOT, SOURCE, render_source
from pre_registration_config import load_config


class GoogleFormsIntegration(unittest.TestCase):
    def test_only_published_responder_links_are_embedded(self):
        config = json.loads((SOURCE / 'pre-registration.json').read_text())
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'site-src').mkdir()
            target = root / 'site-src/pre-registration.json'
            for url in ['https://example.com/form', 'https://docs.google.com.evil.test/forms/d/e/x/viewform',
                        'https://docs.google.com/forms/d/private/edit', 'https://docs.google.com/spreadsheets/d/private/edit']:
                target.write_text(json.dumps({**config, 'google_form_url': url}))
                with self.subTest(url=url), self.assertRaises(ValueError):
                    load_config(root)

    def test_static_page_has_public_form_and_fallback_without_an_api(self):
        pages = json.loads((SOURCE / 'pages.json').read_text())
        markup = render_source('on-kayit/index.html', pages['on-kayit/index.html'])
        self.assertIn(load_config(ROOT)['google_form_url'] + '?embedded=true', markup)
        self.assertIn('id="pr-google-form"', markup)
        self.assertIn('title="Kuantum Sayısal Akademi ön kayıt formu', markup)
        self.assertIn('Formu ayrı sekmede aç', markup)
        for forbidden in ['/api/on-kayit', 'pre-registration.js', 'analytics.js', 'spreadsheets/d/', 'forms/d/1q7']:
            self.assertNotIn(forbidden, markup)
        self.assertIn('snow.js', markup)

    def test_notice_describes_the_real_storage_and_contact(self):
        pages = json.loads((SOURCE / 'pages.json').read_text())
        markup = render_source('on-kayit/aydinlatma/index.html', pages['on-kayit/aydinlatma/index.html'])
        self.assertIn('Google E-Tablolar', markup)
        self.assertIn('Mehmet Serif Bozaslan', markup)
        self.assertIn('Kurum Merkezi Müdürü', markup)
        for obsolete in ['başvuru kabulü kapalıdır', 'başvuru API', 'SMTP']:
            self.assertNotIn(obsolete, markup)


if __name__ == '__main__':
    unittest.main()
