"""The installer must preserve TLS/other sites and restore real files on failed validation."""
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts.configure_billboard_nginx import patch_vhost, configure

DOMAIN = 'kuantumsayisalakademi.com'
SNIPPET = Path('/www/server/panel/vhost/nginx/kuantum-billboard-routes.inc')
ORIGINAL = '''# The existing live site must remain otherwise byte-identical.
server {
    listen 443 ssl;
    server_name kuantumsayisalakademi.com;
    root /www/wwwroot/kuantumsayisalakademi.com;
    ssl_certificate /www/server/panel/vhost/cert/site/fullchain.pem;
    ssl_certificate_key /www/server/panel/vhost/cert/site/privkey.pem;
    location / { try_files $uri $uri/ =404; }
    if ($scheme = http) { return 301 https://$host$request_uri; }
}
'''


class NginxSetupTest(unittest.TestCase):
    def test_preserves_tls_and_existing_routes_byte_for_byte(self):
        changed = patch_vhost(ORIGINAL, SNIPPET)
        addition = '\n    # Kuantum billboard routes (managed)\n    include ' + str(SNIPPET) + ';\n'
        self.assertEqual(ORIGINAL, changed.replace(addition, '', 1))
        self.assertEqual(changed, patch_vhost(changed, SNIPPET))

    def test_other_domains_are_untouched_and_both_http_https_are_connected(self):
        other = 'server { listen 443 ssl; server_name panel.kuantumsayisalakademi.com; location / { proxy_pass http://127.0.0.1:9000; } }\n'
        http = 'server { listen 80; server_name kuantumsayisalakademi.com www.kuantumsayisalakademi.com; return 301 https://$host$request_uri; }\n'
        changed = patch_vhost(other + http + ORIGINAL, SNIPPET)
        self.assertTrue(changed.startswith(other))
        self.assertEqual(2, changed.count('include ' + str(SNIPPET) + ';'))

    def test_comments_quotes_variables_and_nested_blocks_do_not_confuse_parser(self):
        source = '''# server { server_name kuantumsayisalakademi.com; }
server {
 server_name "kuantumsayisalakademi.com";
 set $path ${document_root};
 set $literal "}";
 set $semi ';';
 location / { if ($request_uri ~ "a{1,3}") { return 200 "# { ok }"; } }
}
'''
        changed = patch_vhost(source, SNIPPET)
        self.assertEqual(1, changed.count('include ' + str(SNIPPET)))
        self.assertIn('set $literal "}";', changed)

    def test_unknown_domain_malformed_and_duplicate_routes_are_rejected(self):
        for source in ['server { server_name panel.kuantumsayisalakademi.com; }',
                       'server { server_name kuantumsayisalakademi.com;',
                       ORIGINAL.replace('location / {', 'location /admin/ {'),
                       ORIGINAL.replace('listen 443 ssl;', f'include {SNIPPET}; include {SNIPPET};')]:
            with self.subTest(source=source), self.assertRaises(ValueError):
                patch_vhost(source, SNIPPET)

    def setup_files(self, directory, existing_routes=False):
        folder = Path(directory)
        vhost = folder / 'site.conf'
        vhost.write_text(ORIGINAL)
        vhost.chmod(0o640)
        snippet = folder / 'routes.inc'
        if existing_routes:
            snippet.write_text('# previous routes\n')
            snippet.chmod(0o600)
        source = folder / 'new-routes.inc'
        source.write_text('location ^~ /q/ { proxy_pass http://127.0.0.1:8090; }\n')
        return vhost, snippet, source, folder / 'backups'

    def test_configure_backs_up_tests_reloads_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            vhost, snippet, source, backups = self.setup_files(directory)
            ok = subprocess.CompletedProcess([], 0, '', '')
            with patch('scripts.configure_billboard_nginx.subprocess.run', return_value=ok) as run:
                self.assertTrue(configure(vhost, snippet, source, '/nginx', '/nginx.conf', backups))
                self.assertEqual(3, run.call_count)
                self.assertIn('-s', run.call_args.args[0])
                self.assertFalse(configure(vhost, snippet, source, '/nginx', '/nginx.conf', backups))
            self.assertEqual(source.read_bytes(), snippet.read_bytes())
            files = list(backups.iterdir())
            self.assertEqual(1, len(files))
            self.assertEqual(ORIGINAL, files[0].read_text())
            self.assertEqual(0o600, stat.S_IMODE(files[0].stat().st_mode))
            self.assertEqual(0o640, stat.S_IMODE(vhost.stat().st_mode))

    def test_failed_nginx_validation_restores_original_and_removes_new_snippet(self):
        with tempfile.TemporaryDirectory() as directory:
            vhost, snippet, source, backups = self.setup_files(directory)
            ok = subprocess.CompletedProcess([], 0, '', '')
            fail = subprocess.CompletedProcess([], 1, '', 'duplicate location')
            with patch('scripts.configure_billboard_nginx.subprocess.run', side_effect=[ok, fail, ok, ok]):
                with self.assertRaisesRegex(RuntimeError, 'duplicate location'):
                    configure(vhost, snippet, source, '/nginx', '/nginx.conf', backups)
            self.assertEqual(ORIGINAL, vhost.read_text())
            self.assertFalse(snippet.exists())

    def test_failed_reload_restores_both_existing_files_and_modes(self):
        with tempfile.TemporaryDirectory() as directory:
            vhost, snippet, source, backups = self.setup_files(directory, existing_routes=True)
            ok = subprocess.CompletedProcess([], 0, '', '')
            fail = subprocess.CompletedProcess([], 1, '', 'reload failed')
            with patch('scripts.configure_billboard_nginx.subprocess.run', side_effect=[ok, ok, fail, ok, ok]):
                with self.assertRaisesRegex(RuntimeError, 'reload failed'):
                    configure(vhost, snippet, source, '/nginx', '/nginx.conf', backups)
            self.assertEqual(ORIGINAL, vhost.read_text())
            self.assertEqual('# previous routes\n', snippet.read_text())
            self.assertEqual(0o600, stat.S_IMODE(snippet.stat().st_mode))

    def test_already_broken_nginx_is_not_modified(self):
        with tempfile.TemporaryDirectory() as directory:
            vhost, snippet, source, backups = self.setup_files(directory)
            fail = subprocess.CompletedProcess([], 1, '', 'existing SSL configuration error')
            with patch('scripts.configure_billboard_nginx.subprocess.run', return_value=fail):
                with self.assertRaisesRegex(RuntimeError, 'existing SSL'):
                    configure(vhost, snippet, source, '/nginx', '/nginx.conf', backups)
            self.assertEqual(ORIGINAL, vhost.read_text())
            self.assertFalse(snippet.exists())
            self.assertFalse(backups.exists())

    def test_vhost_symlink_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            vhost, snippet, source, backups = self.setup_files(directory)
            link = Path(directory) / 'enabled-site.conf'
            link.symlink_to(vhost)
            ok = subprocess.CompletedProcess([], 0, '', '')
            with patch('scripts.configure_billboard_nginx.subprocess.run', return_value=ok):
                configure(link, snippet, source, '/nginx', '/nginx.conf', backups)
            self.assertTrue(link.is_symlink())
            self.assertIn('include ' + str(snippet), vhost.read_text())


if __name__ == '__main__':
    unittest.main()
