"""Exercise the public submission boundary without sending real email."""
import json
from pathlib import Path
import unittest

from pre_registration_server import Application, Settings, validate_submission


class PreRegistration(unittest.TestCase):
    def setUp(self):
        self.sent = []
        self.settings = Settings(
            enabled=True, legal_approved=True, notice_published=True, controller_name='Örnek Eğitim Ltd. Şti.',
            retention_days=90, transfer_description='Test altyapısı açıklaması',
            origin='https://kuantumsayisalakademi.com', notice_version='test-version',
            smtp_host='smtp.example.test', smtp_port=465, smtp_user='sender@example.test',
            smtp_password='test-only', smtp_from='sender@example.test',
        )
        self.app = Application(self.settings, sender=lambda data, receipt: self.sent.append((data, receipt)))
        self.headers = {'Origin': self.settings.origin, 'Content-Type': 'application/json'}
        self.payload = {
            'full_name': 'Deniz Örnek', 'phone': '0554 000 00 00', 'email': '',
            'privacy_ack': True, 'adult_ack': True, 'notice_version': 'test-version', 'website': '',
        }

    def submit(self, payload=None, headers=None, client='127.0.0.1'):
        return self.app.handle('POST', '/api/on-kayit', headers or self.headers,
                               json.dumps(payload or self.payload).encode(), client)

    def test_accepted_only_after_email_transport_accepts(self):
        status, body = self.submit()
        self.assertEqual(status, 200)
        self.assertTrue(body['accepted'])
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.sent[0][0]['phone'], '+905540000000')
        self.assertEqual(self.sent[0][1], body['receipt_id'])

    def test_missing_legal_identity_disables_collection(self):
        self.settings.controller_name = ''
        self.assertEqual(self.app.handle('GET', '/api/on-kayit/status', {}, b'', '')[1]['ready'], False)
        self.assertEqual(self.submit()[0], 503)
        self.assertEqual(self.sent, [])

    def test_shipping_config_is_closed_and_recipient_is_fixed(self):
        settings = Settings.from_environment(Path(__file__).resolve().parents[1], {})
        self.assertFalse(settings.ready)
        self.assertEqual(settings.recipient, 'kuantumsayisalakademi@gmail.com')

    def test_unpublished_notice_blocks_even_with_legal_flag(self):
        self.settings.notice_published = False
        self.assertEqual(self.submit()[0], 503)
        self.assertEqual(self.sent, [])

    def test_rejects_cross_origin_missing_ack_and_stale_notice(self):
        self.assertEqual(self.submit(headers={**self.headers, 'Origin': 'https://other.example'})[0], 403)
        for change in ({'privacy_ack': False}, {'adult_ack': False}, {'notice_version': 'old'}):
            with self.subTest(change=change):
                self.assertIn(self.submit({**self.payload, **change})[0], (400, 409))
        self.assertEqual(self.sent, [])

    def test_rejects_injection_extra_fields_and_wrong_types(self):
        for change in ({'full_name': 'Deniz\r\nBcc: other@example.test'}, {'email': 'bad\n@example.test'},
                       {'phone': '123'}, {'full_name': '<script>alert(1)</script>'},
                       {'recipient': 'other@example.test'}, {'privacy_ack': 'true'},
                       {'full_name': 'D' * 101}, {'website': 'https://bot.example'}):
            with self.subTest(change=change):
                self.assertEqual(self.submit({**self.payload, **change})[0], 400)
        self.assertEqual(self.sent, [])

    def test_transport_failure_does_not_report_success(self):
        def fail(*args):
            raise OSError('connection failed')
        self.app.sender = fail
        status, body = self.submit()
        self.assertEqual(status, 502)
        self.assertNotIn('accepted', body)
        self.assertNotIn('connection failed', json.dumps(body))

    def test_rate_limits_repeat_submissions_and_json_size(self):
        self.assertEqual(self.submit()[0], 200)
        self.assertEqual(self.submit()[0], 429)
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.app.handle('POST', '/api/on-kayit', self.headers, b'x' * 4097, 'other')[0], 413)
        self.assertEqual(self.app.handle('POST', '/api/on-kayit', self.headers, b'[]', 'other')[0], 400)
        self.assertEqual(self.app.handle('POST', '/api/on-kayit', {**self.headers, 'Content-Type': 'text/plain'}, b'{}', 'other')[0], 415)

    def test_optional_email_and_phone_normalization(self):
        data = validate_submission({**self.payload, 'email': 'deniz@example.test', 'phone': '+90 (554) 000-00-00'}, 'test-version')
        self.assertEqual(data['email'], 'deniz@example.test')
        self.assertEqual(data['phone'], '+905540000000')


if __name__ == '__main__':
    unittest.main()
