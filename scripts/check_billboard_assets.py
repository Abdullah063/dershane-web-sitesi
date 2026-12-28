#!/usr/bin/env python3
"""Validate exported QR files independently and keep private code out of the static package."""
import hashlib
import json
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image
import zxingcpp
root=Path(__file__).resolve().parents[1]
folder=root/'exports/billboard'
manifest=json.loads((folder/'manifest.json').read_text())
assert not manifest['print_ready']
assert manifest['status']=='LIVE_VERIFICATION_REQUIRED'
results=[]
with zipfile.ZipFile(folder/'kuantum-billboard-qr.zip') as archive:
    for extension in ('svg','png','pdf'):
        files=sorted((folder/extension).glob('*.'+extension))
        assert len(files)==11,(extension,len(files))
        for file in files:
            assert archive.read(extension+'/'+file.name)==file.read_bytes()
    for item in manifest['links']:
        file=next((folder/'png').glob(item['code']+'-*.png'))
        with Image.open(file) as image:
            assert zxingcpp.read_barcode(image).text==item['url']
            assert image.size==(3034,3034)
            results.append(dict(code=item['code'],url=item['url'],dimensions=list(image.size),decoded=True))
    assert archive.read('billboard-links.csv')==(folder/'billboard-links.csv').read_bytes()
assert len((folder/'billboard-links.csv').read_text(encoding='utf-8-sig').splitlines())==12
sys.path.insert(0,str(root/'scripts'))
from package_site import public_files
files=public_files()
private={'server','tests','scripts','site-src','exports','docs','.venv','.git'}
assert not any(file.relative_to(root).parts[0] in private for file in files)
evidence=dict(checked_at=datetime.now(timezone.utc).isoformat(),passed=True,svg_count=11,png_count=11,pdf_count=11,
              zip_matches_all_files=True,csv_rows=11,print_ready=False,static_public_files=len(files),backend_not_in_static_package=True,
              zip_sha256=hashlib.sha256((folder/'kuantum-billboard-qr.zip').read_bytes()).hexdigest(),qr_decoding=results)
(root/'docs/qa/billboard/artifact-evidence.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({key:evidence[key] for key in ('passed','svg_count','png_count','pdf_count','zip_matches_all_files','csv_rows','print_ready','backend_not_in_static_package')},ensure_ascii=False,indent=2))
