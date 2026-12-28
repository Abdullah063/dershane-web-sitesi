#!/usr/bin/env python3
"""Add the managed routes to this domain only; validate, reload, and roll back on failure."""
import argparse
import os
import stat
import subprocess
import tempfile
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

DOMAIN = 'kuantumsayisalakademi.com'


@dataclass
class Block:
    words: list
    opening: int
    closing: int = 0
    directives: list = field(default_factory=list)
    children: list = field(default_factory=list)


def tokens(text):
    """Read Nginx delimiters while respecting comments, quotes, escapes and ${vars}."""
    index = 0
    while index < len(text):
        char = text[index]
        if char.isspace():
            index += 1
            continue
        if char == '#':
            newline = text.find('\n', index)
            index = len(text) if newline < 0 else newline + 1
            continue
        start = index
        if char in '{};':
            index += 1
            yield char, start, index, True
            continue
        value = ''
        while index < len(text):
            char = text[index]
            if char.isspace() or char in '{};#':
                break
            if char in ('"', "'"):
                quote = char
                index += 1
                while index < len(text) and text[index] != quote:
                    if text[index] == '\\' and index + 1 < len(text):
                        index += 1
                    value += text[index]
                    index += 1
                if index == len(text):
                    raise ValueError('Nginx yapılandırmasında kapanmamış tırnak var.')
                index += 1
            elif char == '\\' and index + 1 < len(text):
                value += text[index + 1]
                index += 2
            elif text.startswith('${', index):
                end = text.find('}', index + 2)
                if end < 0:
                    raise ValueError('Geçersiz Nginx değişkeni.')
                value += text[index:end + 1]
                index = end + 1
            else:
                value += char
                index += 1
        if index == start:
            raise ValueError('Nginx yapılandırması okunamadı.')
        yield value, start, index, False


def blocks(text):
    root = Block([], 0)
    stack = [root]
    words = []
    for token, start, end, structural in tokens(text):
        if structural and token == '{':
            block = Block(words, end)
            stack[-1].children.append(block)
            stack.append(block)
            words = []
        elif structural and token == '}':
            if len(stack) == 1 or words:
                raise ValueError('Geçersiz Nginx blok yapısı.')
            stack.pop().closing = start
        elif structural and token == ';':
            stack[-1].directives.append(words)
            words = []
        else:
            words.append(token)
    if len(stack) != 1 or words:
        raise ValueError('Tamamlanmamış Nginx yapılandırması.')
    return root


def patch_vhost(text, snippet, domain=DOMAIN):
    root = blocks(text)
    insertions = []
    matched = 0

    def visit(block):
        nonlocal matched
        if block.words == ['server']:
            names = [word for directive in block.directives if directive[:1] == ['server_name'] for word in directive[1:]]
            if domain in names:
                matched += 1
                includes = sum(directive == ['include', str(snippet)] for directive in block.directives)
                if includes > 1:
                    raise ValueError('Yönetilen Nginx include satırı birden fazla kez eklenmiş.')
                for child in block.children:
                    if child.words[:1] == ['location'] and any(
                        word.rstrip('/') in ('/admin', '/q', '/reklam-assets') for word in child.words[1:]
                    ):
                        raise ValueError('Bu alan adında mevcut QR/yönetim location ayarı var; değiştirilmeden durduruldu.')
                if not includes:
                    insertions.append(block.opening)
        for child in block.children:
            visit(child)

    visit(root)
    if not matched:
        raise ValueError('Beklenen alan adına ait server bloğu bulunamadı; başka alan adı değiştirilmedi.')
    for offset in sorted(insertions, reverse=True):
        text = text[:offset] + '\n    # Kuantum billboard routes (managed)\n    include ' + str(snippet) + ';\n' + text[offset:]
    return text


def atomic_write(path, data, mode):
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix='.kuantum-', dir=str(path.parent))
    try:
        with os.fdopen(descriptor, 'wb') as file:
            os.fchmod(file.fileno(), mode)
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def run_nginx(binary, config, reload=False):
    command = [str(binary), '-s', 'reload'] if reload else [str(binary), '-t']
    result = subprocess.run(command + ['-c', str(config)], capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout).strip() or 'Nginx komutu başarısız.')


def configure(vhost, snippet, source, binary, config, backups):
    vhost = Path(vhost).resolve(strict=True)
    snippet = Path(snippet)
    if snippet.is_symlink():
        raise ValueError('Yönlendirme parçası sembolik bağlantı olamaz.')
    original = vhost.read_bytes()
    changed = patch_vhost(original.decode('utf-8'), snippet).encode('utf-8')
    routes = Path(source).read_bytes()
    previous_routes = snippet.read_bytes() if snippet.exists() else None
    original_mode = stat.S_IMODE(vhost.stat().st_mode)
    snippet_mode = stat.S_IMODE(snippet.stat().st_mode) if snippet.exists() else 0o644
    # Refuse to build on an already broken Nginx installation.
    run_nginx(binary, config)
    if original == changed and previous_routes == routes:
        return False
    backups = Path(backups)
    backups.mkdir(parents=True, exist_ok=True, mode=0o700)
    label = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:8]
    for name, content in ((vhost.name, original), (snippet.name, previous_routes)):
        if content is not None:
            atomic_write(backups / (label + '-' + name), content, 0o600)
    try:
        atomic_write(snippet, routes, 0o644)
        atomic_write(vhost, changed, original_mode)
        run_nginx(binary, config)
        run_nginx(binary, config, reload=True)
    except Exception:
        atomic_write(vhost, original, original_mode)
        if previous_routes is None:
            snippet.unlink(missing_ok=True)
        else:
            atomic_write(snippet, previous_routes, snippet_mode)
        # Keep the original failure visible. Existing workers retain the old config.
        try:
            run_nginx(binary, config)
            run_nginx(binary, config, reload=True)
        except RuntimeError:
            pass
        raise
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vhost', type=Path, required=True)
    parser.add_argument('--snippet', type=Path, required=True)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--nginx', type=Path, required=True)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--backups', type=Path, default=Path('/var/backups/kuantum-billboard/nginx'))
    args = parser.parse_args()
    changed = configure(args.vhost, args.snippet, args.source, args.nginx, args.config, args.backups)
    print('Nginx yolları yedeklenip doğrulanarak güncellendi.' if changed else 'Nginx yolları zaten güncel; mevcut ayarlar korundu.')


if __name__ == '__main__':
    main()
