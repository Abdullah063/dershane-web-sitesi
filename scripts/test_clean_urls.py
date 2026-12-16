"""Regression checks for clean URLs and unchanged layout/asset destinations."""
import json
import posixpath
import re
import unittest
import csv
import subprocess
import sys
import tempfile
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
from build_site import ROOT, SOURCE, render, render_source, generated_files
from clean_urls import output_path, public_path, rewrite_page
from optimize_page import bundle_styles

class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.assets = []
        self.links = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'meta' and attrs.get('property') in ('og:url',): attrs.pop('content', None)
        self.tags.append((tag, {k: v for k, v in attrs.items() if k not in ('href','src','action','srcset','data-sticky','defer','async')}))
        for key in ('src', 'data-sticky'):
            if key in attrs and tag != 'script': self.assets.append(attrs[key])
        if 'srcset' in attrs:
            self.assets.extend(item.strip().split()[0] for item in attrs['srcset'].split(','))
        if tag == 'a' and 'href' in attrs: self.links.append(attrs['href'])

def destination(url, page):
    p = urlsplit(url)
    if p.scheme or p.netloc or not p.path: return url
    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(page), unquote(p.path)))
    pages = json.loads((SOURCE / 'pages.json').read_text())
    if resolved in pages:
        resolved = posixpath.dirname(output_path(resolved)) or '.'
    return resolved + ('?' + p.query if p.query else '')

class CleanURLs(unittest.TestCase):
    def test_new_page_styles_bundle_before_output_directory_exists(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'assets').mkdir()
            (root / 'assets/form.css').write_text('body { color: #123456; }')
            markup = '<head><link rel="stylesheet" href="../../assets/form.css"></head>'
            result = bundle_styles(markup, 'new/nested/index.html', root)
            self.assertNotIn('href="../../assets/form.css"', result)
            self.assertIn('color: #123456', next((root / 'assets/kuantum/generated').glob('*.css')).read_text())

    def test_cloudflare_import_and_static_fallbacks_agree(self):
        pages = json.loads((SOURCE / 'pages.json').read_text())
        seo = json.loads((SOURCE / 'seo.json').read_text())
        domain = seo['domain']
        host = urlsplit(domain).hostname
        csv_text = subprocess.check_output(
            [sys.executable, ROOT / 'scripts/cloudflare_redirects.py'], text=True)
        rows = list(csv.reader(csv_text.splitlines()))
        self.assertIn(['www.' + host + '/', domain + '/', '301',
                       'TRUE', 'FALSE', 'TRUE', 'TRUE'], rows)
        redirects = {row[0]: row[1] for row in rows}
        self.assertEqual(len(rows), len(redirects))
        for source in pages:
            self.assertNotIn(host + '/' + public_path(source), redirects)
        for old, new in seo['aliases'].items():
            canonical = domain + '/' + public_path(new)
            for file in {old, output_path(old)}:
                self.assertEqual(redirects[host + '/' + file], canonical)
                markup = (ROOT / file).read_text()
                self.assertIn(f'rel="canonical" href="{canonical}"', markup)
                self.assertIn('http-equiv="refresh"', markup)
                self.assertNotIn('noindex', markup)

    def test_retired_course_routes_redirect_permanently(self):
        rules = (ROOT / '.htaccess').read_text()
        for path in ('kurslar/12-sinif-yks-hazirlik-kursu',
                     'kurslar/12-sinif-yks-hazirlik-kursu/',
                     'kurslar/12-sinif-yks-hazirlik-kursu/index.html',
                     '12-sinif-egitim-kursu/index.html'):
            matches = [target for pattern, target in
                       re.findall(r'^RewriteRule (\S+) (\S+) \[R=301,L\]$', rules, re.M)
                       if re.fullmatch(pattern, path)]
            self.assertEqual(matches, ['/12-sinif-egitim-kursu/'], path)

    def test_all_pages_preserve_layout_assets_and_use_clean_links(self):
        pages = json.loads((SOURCE / 'pages.json').read_text())
        for source, data in pages.items():
            with self.subTest(source=source):
                before, after = Document(), Document()
                before.feed(render_source(source, data)); after.feed(render(source, data))
                self.assertEqual(before.tags, after.tags)
                self.assertEqual([destination(u,source) for u in before.assets],
                                 [destination(u,output_path(source)) for u in after.assets])
                self.assertFalse(any(urlsplit(u).path.endswith('.html') for u in after.links))
                self.assertEqual((ROOT/output_path(source)).read_text(),render(source,data))
    def test_query_fragment_and_external_urls(self):
        pages = {'index.html': {}, 'kurs.html': {}, 'iletisim/index.html': {}}
        text = '<a href="kurs.html?x=1&amp;y=2#bilgi">Kurs</a><a href="https://example.com/a.html">Dış</a><img src="assets/a.png">'
        result = rewrite_page(text, 'kurs.html', pages)
        self.assertIn('href="./?x=1&amp;y=2#bilgi"',result)
        self.assertIn('href="https://example.com/a.html"',result)
        self.assertIn('src="../assets/a.png"',result)
    def test_redirect_outputs_preserve_query_and_fragment(self):
        pages = json.loads((SOURCE/'pages.json').read_text())
        outputs = generated_files(pages)
        for source in pages:
            if source != output_path(source):
                self.assertIn('location.search + location.hash',outputs[source])
                self.assertIn('http-equiv="refresh"',outputs[source])
        self.assertIn('THE_REQUEST',outputs['.htaccess'])

if __name__ == '__main__': unittest.main()
