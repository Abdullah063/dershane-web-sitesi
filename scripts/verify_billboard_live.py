#!/usr/bin/env python3
"""HEAD-only production redirect verification; never count tests as ad openings."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.parse import urlsplit, parse_qs


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def canonical(url):
    parts=urlsplit(url)
    return parts.scheme,parts.netloc,parts.path,parse_qs(parts.query)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest',type=Path,default=Path('exports/billboard/manifest.json'))
    parser.add_argument('--output',type=Path,default=Path('exports/billboard/live-verification.json'))
    args=parser.parse_args()
    manifest=json.loads(args.manifest.read_text())
    results=[]
    opener=build_opener(NoRedirect)
    for link in manifest['links']:
        if link['url']!='https://kuantumsayisalakademi.com/q/'+link['code']:
            raise SystemExit('Beklenmeyen kaynak domain/kod. Doğrulama durduruldu.')
        try:
            try:
                response=opener.open(Request(link['url'],method='HEAD',headers={'User-Agent':'Kuantum-QR-Verification/1.0'}),timeout=10)
            except HTTPError as error:
                response=error
            with response:
                status=response.code
                headers=response.headers
                location=headers.get('Location','')
                valid=(status==302 and headers.get('X-QR-Code')==link['code'] and
                       'no-store' in headers.get('Cache-Control','') and
                       canonical(location)==canonical(link['expected_target']))
                results.append(dict(code=link['code'],status=status,location=location,passed=valid))
        except (URLError,OSError) as error:
            results.append(dict(code=link['code'],passed=False,error=type(error).__name__))
    passed=len(results)==11 and all(row['passed'] for row in results)
    evidence=dict(checked_at=datetime.now(timezone.utc).isoformat(),method='HEAD',all_passed=passed,
                  print_ready=False,note='Fiziksel prova/telefon testi ve kurum baskı onayı ayrıca gerekli.',results=results)
    args.output.write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(evidence,ensure_ascii=False,indent=2))
    raise SystemExit(0 if passed else 1)


if __name__=='__main__':
    main()
