"""Print a headerless CSV for Cloudflare Bulk Redirects."""
import csv
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

from clean_urls import redirect_paths


def main():
    source = Path(__file__).resolve().parents[1] / 'site-src'
    pages = json.loads((source / 'pages.json').read_text())
    seo = json.loads((source / 'seo.json').read_text())
    domain = seo['domain'].rstrip('/')
    host = urlsplit(domain).hostname
    writer = csv.writer(sys.stdout, lineterminator='\n')
    for path, target in sorted(redirect_paths(pages, seo['aliases']).items()):
        writer.writerow([host + '/' + path, domain + '/' + target, 301, 'TRUE'])
    # A scheme-less source covers HTTP and HTTPS. Keep the path and query on www.
    writer.writerow(['www.' + host + '/', domain + '/', 301, 'TRUE', 'FALSE', 'TRUE', 'TRUE'])


if __name__ == '__main__':
    main()
