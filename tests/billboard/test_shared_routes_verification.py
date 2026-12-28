"""Exercise the cutover's real HEAD verifier against a local CDN response fixture."""
import contextlib
import io
import json
import re
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit
from urllib.request import Request


class SharedRouteVerificationTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.expected = Path(self.folder.name) / 'expected.json'
        self.targets = {f'BB{number:02}': f'https://wa.me/905542182626?text={number}' for number in range(1, 12)}
        self.expected.write_text(json.dumps(self.targets))
        self.requests = []
        self.bad_target = False
        self.no_cache_header = False
        outer = self

        class Edge(BaseHTTPRequestHandler):
            def do_HEAD(self):
                agent = self.headers.get('User-Agent', '')
                outer.requests.append((self.command, self.path, agent))
                if agent.startswith('Python-urllib/'):
                    self.send_response(403)
                else:
                    code = self.path.rsplit('/', 1)[-1]
                    self.send_response(302)
                    self.send_header('Location', 'https://wa.me/905542182626?text=wrong' if outer.bad_target else outer.targets[code])
                    self.send_header('X-QR-Code', code)
                    if not outer.no_cache_header:
                        self.send_header('Cache-Control', 'no-store')
                self.end_headers()

            def do_GET(self):
                outer.requests.append(('GET', self.path, ''))
                self.send_response(500)
                self.end_headers()

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Edge)
        self.worker = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.worker.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.worker.join()
        self.folder.cleanup()

    def verify(self):
        source = Path('server/deploy/connect-panel.sh').read_text()
        program = re.findall(r"<<'PY'\n(.*?)\nPY", source, re.S)[1]

        def local_request(url, *args, **kwargs):
            self.assertEqual('kuantumsayisalakademi.com', urlsplit(url).hostname)
            local = f'http://127.0.0.1:{self.server.server_port}' + urlsplit(url).path
            return Request(local, *args, **kwargs)

        with patch('sys.argv', ['verify', str(self.expected)]), patch('urllib.request.Request', side_effect=local_request), contextlib.redirect_stdout(io.StringIO()):
            exec(compile(program, 'cutover-head-verifier', 'exec'), {})

    def test_verifies_eleven_routes_when_edge_rejects_generic_python_clients(self):
        self.verify()
        self.assertEqual(11, len(self.requests))
        self.assertTrue(all(method == 'HEAD' for method, _, _ in self.requests))
        self.assertTrue(all(agent == 'Kuantum-QR-Verification/1.0' for _, _, agent in self.requests))

    def test_wrong_destination_stops_cutover_without_following_redirect(self):
        self.bad_target = True
        with self.assertRaises(SystemExit):
            self.verify()
        self.assertEqual(['HEAD'], [item[0] for item in self.requests])

    def test_missing_no_store_stops_cutover(self):
        self.no_cache_header = True
        with self.assertRaises(SystemExit):
            self.verify()


if __name__ == '__main__':
    unittest.main()
