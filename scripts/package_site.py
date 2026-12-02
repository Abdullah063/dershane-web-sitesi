#!/usr/bin/env python3
"""Copy only the public files to yayin/ so sources and scripts are never uploaded."""
import html
import json
from pathlib import Path
import re
import shutil
from urllib.parse import unquote, urlsplit
from build_site import ROOT, SOURCE, generated_files

TARGET = ROOT / 'yayin'


def public_files():
    outputs = generated_files(json.loads((SOURCE / 'pages.json').read_text()))
    found = {ROOT / name for name in outputs}
    queue = list(found)
    # Elementor requests these by name while the page is running.
    for pattern in ('elementor/assets/js/**/*.js', 'elementor-pro/assets/js/**/*.js',
                    'elementor/assets/lib/dialog/*', 'elementor/assets/lib/share-link/*',
                    'elementor/assets/lib/swiper/**/*', 'elementor/assets/css/conditionals/*'):
        for file in (ROOT / 'wp-content/plugins').glob(pattern):
            if file.is_file() and file not in found:
                found.add(file); queue.append(file)

    def add(value, base):
        value = html.unescape(value).replace('\\/', '/').strip()
        if len(value) > 220 or re.search(r"[{}()]", value):
            return
        parts = urlsplit(value)
        if parts.netloc == 'kuantumsayisalakademi.com':
            path = parts.path.lstrip('/'); base = ROOT
        elif parts.scheme or parts.netloc or not parts.path:
            return
        else:
            path = parts.path
        if path.startswith('/'):
            base = ROOT; path = path.lstrip('/')
        # Some exported names contain a literal query string.
        for name in (unquote(path), unquote(path) + '?' + parts.query):
            file = (base / name).resolve()
            if file.is_file() and file.is_relative_to(ROOT) and file not in found:
                found.add(file); queue.append(file)

    while queue:
        file = queue.pop()
        if not re.search(r'\.(?:html|css|js|svg|json)(?:\?|$)', file.name):
            continue
        text = file.read_text(errors='replace')
        values = re.findall(r'''(?:href|src|content|data-[\w-]+)=["']([^"']+)''', text)
        values += re.findall(r'''url\(\s*["']?([^)"']+)''', text)
        values += re.findall(r'''["']([^"'\s<>]+\.(?:js|css|png|jpe?g|webp|svg|woff2?)[^"'\s<>]*)["']''', text)
        for item in re.findall(r'srcset="([^"]+)"', text):
            values += [part.split()[0] for part in item.split(',') if part.strip()]
        for value in values:
            add(value, file.parent)
            if re.search(r'\.js(?:\?|$)', file.name):
                add(value, ROOT)
    return found


def main():
    if TARGET.exists():
        shutil.rmtree(TARGET)
    files = public_files()
    for file in files:
        target = TARGET / file.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(file, target)
    size = sum(f.stat().st_size for f in files)
    print(f'yayin/: {len(files)} files, {size / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
