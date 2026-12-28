"""Integration tests use temporary databases; never modify real ad statistics."""
import io
import json
import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit
from PIL import Image
import zxingcpp
from werkzeug.security import generate_password_hash
from server.billboard.app import create_app
from server.billboard import analytics, db, domain, qr

HEADERS={'User-Agent':'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Version/18.0 Mobile/15E148 Safari/604.1', 'Accept':'text/html','Sec-Fetch-Dest':'document'}


class BillboardTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/'test.sqlite3'
        self.app=create_app(dict(TESTING=True,SECRET_KEY='s'*48,TRACKING_SECRET='t'*48,
            DATABASE=str(self.path),UPLOAD_FOLDER=str(Path(self.temp.name)/'uploads'),SESSION_COOKIE_SECURE=False))
        db.migrate(self.path)
        with db.transaction(self.path) as connection:
            domain.seed(connection)
            for username,role in [('admin','admin'),('viewer','viewer')]:
                connection.execute('INSERT INTO users(username,password_hash,role) VALUES (?,?,?)',
                                   (username,generate_password_hash('test-password-12345',method='pbkdf2:sha256:1000000'),role))
        self.client=self.app.test_client()

    def tearDown(self):
        self.temp.cleanup()

    def scalar(self,sql,args=()):
        with db.transaction(self.path) as connection:
            return connection.execute(sql,args).fetchone()[0]

    def csrf(self):
        with self.client.session_transaction() as session:
            session['csrf']='test-csrf'
        return 'test-csrf'

    def login(self,username='admin'):
        return self.client.post('/admin/login',data=dict(username=username,password='test-password-12345',csrf=self.csrf()))

    def post(self,path,**data):
        return self.client.post(path,data=dict(csrf=self.csrf(),**data))

    def fields(self,**changes):
        result=dict(name='Deneme reklamı',code='TEST01',phone=domain.DEFAULT_PHONE,message='Türkçe: öğrenci, sömestr, görüşme',
                    category='Billboard',campaign_id='1',cost='1250.50',active='1',append_code='1')
        result.update(changes)
        return result

    def test_idempotent_migration_and_seed_preserve_edits(self):
        with db.transaction(self.path) as connection:
            connection.execute("UPDATE ads SET location='Eskişehir' WHERE code='BB01'")
        db.migrate(self.path)
        with db.transaction(self.path) as connection:
            domain.seed(connection)
        self.assertEqual(11,self.scalar('SELECT COUNT(*) FROM ads'))
        self.assertEqual('Eskişehir',self.scalar("SELECT location FROM ads WHERE code='BB01'"))
        self.assertEqual(0,self.scalar('SELECT COUNT(*) FROM openings'))
        self.assertEqual(0,self.scalar('SELECT COUNT(*) FROM conversions'))

    def test_all_eleven_redirect_encode_turkish_and_count(self):
        for i in range(1,12):
            code=f'BB{i:02}'
            response=self.client.get('/q/'+code,headers=HEADERS)
            self.assertEqual(302,response.status_code)
            self.assertEqual(code,response.headers['X-QR-Code'])
            self.assertIn('no-store',response.headers['Cache-Control'])
            parts=urlsplit(response.location)
            self.assertEqual('wa.me',parts.netloc)
            self.assertEqual('/'+domain.DEFAULT_PHONE,parts.path)
            text=parse_qs(parts.query)['text'][0]
            self.assertIn('('+code+')',text)
            self.assertIn('istiyorum',text)
        self.assertEqual(11,self.scalar('SELECT SUM(count) FROM openings'))

    def test_deduplication_and_bot_prefetch_head_filtering(self):
        for _ in range(3):
            self.client.get('/q/BB01',headers=HEADERS)
        self.assertEqual(1,self.scalar('SELECT SUM(count) FROM openings'))
        for headers in [dict(HEADERS,**{'User-Agent':'WhatsApp/2.0'}),dict(HEADERS,**{'Purpose':'prefetch'}),
                        dict(HEADERS,**{'Sec-Purpose':'prefetch;prerender'}),dict(HEADERS,**{'Accept':'image/png'}),
                        dict(HEADERS,**{'Sec-Fetch-Dest':'image'}),dict(HEADERS,**{'User-Agent':''})]:
            self.assertEqual(302,self.client.get('/q/BB02',headers=headers).status_code)
        self.assertEqual(302,self.client.head('/q/BB03',headers=HEADERS).status_code)
        self.assertEqual(1,self.scalar('SELECT SUM(count) FROM openings'))

    def test_unknown_code_and_query_cannot_open_redirect(self):
        self.assertEqual(404,self.client.get('/q/UNKNOWN',headers=HEADERS).status_code)
        response=self.client.get('/q/BB01?url=https://evil.example&test=1',headers=HEADERS)
        self.assertEqual('wa.me',urlsplit(response.location).hostname)
        self.assertEqual(1,self.scalar('SELECT SUM(count) FROM openings'))

    def test_tracking_failure_still_redirects_to_configured_target(self):
        with patch('server.billboard.tracking.record_opening',side_effect=sqlite3.OperationalError('locked')):
            response=self.client.get('/q/BB01',headers=HEADERS)
        self.assertEqual(302,response.status_code)
        self.assertIn('BB01',response.location)

    def test_private_data_not_persisted(self):
        self.client.get('/q/BB01',headers=HEADERS)
        with db.transaction(self.path) as connection:
            dump='\n'.join(connection.iterdump())
        self.assertNotIn('127.0.0.1',dump)
        self.assertNotIn('iPhone',dump)
        self.assertNotIn('User-Agent',dump)
        self.assertIn('hour TEXT',dump)

    def test_unauthorized_access_and_csrf(self):
        for path in ['/admin/','/admin/reklam/qr','/admin/reklam/istatistikler.csv','/admin/reklam/1/qr.svg','/admin/reklam/toplu.zip']:
            self.assertEqual(302,self.client.get(path).status_code)
        self.assertEqual(400,self.client.post('/admin/login',data={'username':'admin'}).status_code)
        self.login()
        self.assertEqual(400,self.client.post('/admin/reklam/1/arsiv').status_code)

    def test_viewer_can_read_but_cannot_write(self):
        self.login('viewer')
        self.assertEqual(200,self.client.get('/admin/reklam/qr').status_code)
        self.assertEqual(403,self.post('/admin/reklam/yeni',**self.fields()).status_code)
        self.assertEqual(403,self.post('/admin/reklam/1/arsiv').status_code)
        self.assertEqual(403,self.post('/admin/reklam/kampanyalar',name='Unauthorized').status_code)
        self.assertEqual(403,self.post('/admin/reklam/ayarlar',fallback_url='https://wa.me/905542182626').status_code)

    def test_login_limit_and_revoked_session(self):
        token=self.csrf()
        for _ in range(10):
            self.client.post('/admin/login',data=dict(csrf=token,username='admin',password='wrong'))
        self.assertEqual(429,self.login().status_code)
        other=self.app.test_client()
        with other.session_transaction() as session:
            session.update(uid=1,version=1)
        with db.transaction(self.path) as connection:
            connection.execute('UPDATE users SET auth_version=2 WHERE id=1')
        self.assertEqual(302,other.get('/admin/').status_code)

    def test_all_pages_render_and_security_headers(self):
        self.login()
        for path in ['/admin/','/admin/reklam/qr','/admin/reklam/yeni','/admin/reklam/1','/admin/reklam/1/duzenle',
                     '/admin/reklam/istatistikler','/admin/reklam/kampanyalar','/admin/reklam/ayarlar']:
            response=self.client.get(path)
            self.assertEqual(200,response.status_code,path)
            self.assertIn('no-store',response.headers['Cache-Control'])
            self.assertIn("script-src 'self'",response.headers['Content-Security-Policy'])
            self.assertEqual('DENY',response.headers['X-Frame-Options'])

    def test_crud_archive_duplicate_and_permanent_code(self):
        self.login()
        response=self.post('/admin/reklam/yeni',**self.fields())
        self.assertEqual(302,response.status_code)
        ad_id=self.scalar("SELECT id FROM ads WHERE code='TEST01'")
        self.assertEqual(125050,self.scalar('SELECT cost_cents FROM ads WHERE id=?',(ad_id,)))
        self.assertEqual(302,self.post(f'/admin/reklam/{ad_id}/duzenle',**self.fields(code='CHANGED',name='Değişti')).status_code)
        self.assertEqual('TEST01',self.scalar('SELECT code FROM ads WHERE id=?',(ad_id,)))
        self.post(f'/admin/reklam/{ad_id}/arsiv')
        response=self.post('/admin/reklam/yeni',**self.fields())
        self.assertIn('daha önce',response.get_data(as_text=True))
        self.post(f'/admin/reklam/{ad_id}/cogalt',code='TEST02')
        self.assertEqual(0,self.scalar("SELECT active FROM ads WHERE code='TEST02'"))
        self.assertEqual(0,self.scalar("SELECT cost_cents FROM ads WHERE code='TEST02'"))
        with db.transaction(self.path) as connection:
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute("DELETE FROM ads WHERE code='TEST01'")
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute("UPDATE ads SET code='REUSED' WHERE code='TEST01'")

    def test_targets_are_allowlisted_and_no_loops(self):
        for value in ['https://evil.example/x','javascript:alert(1)','//evil.example','https://wa.me.evil.example/x',
                      'https://wa.me@evil.example/x','https://wa.me/905542182626\r\nX:1',
                      'https://kuantumsayisalakademi.com/q/BB02','https://kuantumsayisalakademi.com/%71/BB02',
                      'https://wa.me:8443/905542182626','https://kuantumsayisalakademi.com/admin/',
                      'https://kuantumsayisalakademi.com/foo/../q/BB01',
                      'https://kuantumsayisalakademi.com//q/BB01']:
            with self.subTest(value=value),self.assertRaises(ValueError):
                domain.safe_url(value,self.app.config['ALLOWED_TARGET_HOSTS'],self.app.config['OWN_HOST'])

    def test_inactive_archived_and_dates_use_fallback_without_count(self):
        self.login()
        self.post('/admin/reklam/ayarlar',fallback_url='https://kuantumsayisalakademi.com/on-kayit/')
        self.client=self.app.test_client()
        for column,value in [('active',0),('archived',1),('starts_on','2099-01-01'),('ends_on','2000-01-01')]:
            with db.transaction(self.path) as connection:
                connection.execute("UPDATE ads SET active=1,archived=0,starts_on='',ends_on='' WHERE code='BB01'")
                connection.execute(f"UPDATE ads SET {column}=? WHERE code='BB01'",(value,))
            response=self.client.get('/q/BB01',headers=HEADERS)
            self.assertEqual('https://kuantumsayisalakademi.com/on-kayit/',response.location)
        self.assertEqual(0,self.scalar('SELECT COUNT(*) FROM openings'))

    def test_admin_tests_do_not_count(self):
        self.login()
        self.assertEqual(302,self.post('/admin/reklam/1/test').status_code)
        self.assertEqual(302,self.client.get('/admin/reklam/1/test').status_code)
        self.client.get('/q/BB01',headers=HEADERS)
        self.assertEqual(0,self.scalar('SELECT COUNT(*) FROM openings'))

    def test_manual_conversions_date_filters_and_ratios(self):
        self.login()
        today=domain.now().date().isoformat()
        self.post('/admin/reklam/1/donusum',day=today,messages='5',calls='3',meetings='2',registrations='1')
        self.post('/admin/reklam/1/donusum',day=today,messages='6',calls='4',meetings='3',registrations='2')
        with db.transaction(self.path) as connection:
            connection.execute('INSERT INTO openings VALUES (1,?,20)',(today+'T12',))
            connection.execute('UPDATE ads SET cost_cents=100000 WHERE id=1')
            report=analytics.report(connection,dict(period='today'),1)
        ad=report['ads'][0]
        self.assertEqual(6,ad['messages'])
        response = self.client.get('/admin/reklam/1/donusum?day=' + today)
        self.assertEqual(6, response.json['messages'])
        self.assertEqual(30,ad['message_rate'])
        self.assertEqual(10,ad['registration_rate'])
        self.assertEqual(500,ad['acquisition_cost'])
        self.assertEqual(50,report['per_opening'])
        self.assertEqual(400,self.post('/admin/reklam/1/donusum',day=today,messages='-1').status_code)
        self.assertEqual(400,self.client.get('/admin/reklam/istatistikler?period=custom&start=2027-02-02&end=2027-01-01').status_code)

    def test_zero_denominators_not_fabricated(self):
        with db.transaction(self.path) as connection:
            report=analytics.report(connection,{})
        self.assertIsNone(report['per_opening'])
        self.assertIsNone(report['best'])
        self.assertTrue(all(ad['message_rate'] is None and ad['acquisition_cost'] is None for ad in report['ads']))

    def test_filtered_aggregations_and_istanbul_boundary(self):
        with db.transaction(self.path) as connection:
            connection.execute("UPDATE ads SET location='Tepebaşı',category='Instagram' WHERE id=1")
            connection.execute("INSERT INTO openings VALUES (1,'2027-01-01T00',2)")
            connection.execute("INSERT INTO openings VALUES (2,'2026-12-31T23',7)")
            report=analytics.report(connection,dict(period='custom',start='2027-01-01',end='2027-01-01',location='Tepebaşı',category='Instagram',campaign_id='1'))
        self.assertEqual(2,report['total'])
        self.assertEqual(1,len(report['ads']))
        self.assertEqual(2,report['charts'][1][1][0][1])
        self.assertEqual('Europe/Istanbul',str(domain.TZ))

    def test_upload_reencodes_image_and_rejects_svg(self):
        self.login()
        image=io.BytesIO()
        Image.new('RGB',(80,40),'red').save(image,format='PNG')
        response=self.post('/admin/reklam/1/duzenle',**self.fields(image=(io.BytesIO(image.getvalue()),'test.png')))
        self.assertEqual(302,response.status_code)
        name=self.scalar('SELECT image FROM ads WHERE id=1')
        self.assertRegex(name,r'^[a-f0-9]{32}\.webp$')
        with Image.open(Path(self.app.config['UPLOAD_FOLDER'])/name) as stored:
            self.assertEqual('WEBP',stored.format)
        with self.client.get('/admin/reklam/gorsel/'+name) as response:
            self.assertEqual(200,response.status_code)
        response=self.post('/admin/reklam/1/duzenle',**self.fields(image=(io.BytesIO(b'<svg/>'),'bad.svg')))
        self.assertEqual(200,response.status_code)
        self.assertEqual(name,self.scalar('SELECT image FROM ads WHERE id=1'))

    def test_qr_all_eleven_independently_decoded_and_quiet_zone(self):
        with db.transaction(self.path) as connection:
            ads=connection.execute('SELECT * FROM ads ORDER BY code').fetchall()
        for ad in ads:
            url=self.app.config['BASE_URL']+'/q/'+ad['code']
            for color in ['#0E2A3F','#000000']:
                image=Image.open(io.BytesIO(qr.render(url,'png',color)))
                self.assertGreaterEqual(image.width,3000)
                self.assertEqual(url,zxingcpp.read_barcode(image).text)
                self.assertEqual((255,255,255),image.getpixel((0,0)))
            grid=qr.matrix(url)
            self.assertFalse(any(any(row) for row in grid[:4]))
            self.assertFalse(any(row[:4].count(True) for row in grid))
            svg=qr.render(url,'svg').decode()
            self.assertIn('fill="#0E2A3F"',svg)
            self.assertTrue(qr.render(url,'pdf').startswith(b'%PDF'))

    def test_download_zip_csv_and_formula_safety(self):
        self.login()
        response=self.client.get('/admin/reklam/toplu.zip')
        self.assertEqual(200,response.status_code)
        archive=zipfile.ZipFile(io.BytesIO(response.data))
        self.assertEqual(11,len([n for n in archive.namelist() if n.endswith('.svg')]))
        self.assertEqual(11,len([n for n in archive.namelist() if n.endswith('.png')]))
        self.assertEqual(11,len([n for n in archive.namelist() if n.endswith('.pdf')]))
        self.assertIn('BB01',archive.read('billboard-links.csv').decode('utf-8-sig'))
        self.assertEqual(200,self.client.get('/admin/reklam/istatistikler.csv').status_code)
        self.assertIn("'=HYPERLINK",qr.csv_bytes([['=HYPERLINK("bad")']]).decode())

    def test_concurrent_requests_only_count_once(self):
        def visit(_):
            with self.app.test_client() as client:
                return client.get('/q/BB01',headers=HEADERS).status_code
        with ThreadPoolExecutor(max_workers=6) as pool:
            self.assertTrue(all(code==302 for code in pool.map(visit,range(12))))
        self.assertEqual(1,self.scalar('SELECT SUM(count) FROM openings'))

    def test_invalid_cost_and_dates_rejected(self):
        self.login()
        for changes in [dict(cost='NaN'),dict(cost='-1'),dict(cost='1.001'),dict(phone='bad'),
                        dict(starts_on='2027-02-01',ends_on='2027-01-01'),dict(target_url='https://evil.example')]:
            self.assertEqual(200,self.post('/admin/reklam/yeni',**self.fields(**changes)).status_code)
        self.assertEqual(11,self.scalar('SELECT COUNT(*) FROM ads'))

    def test_repeated_opening_counts_again_after_guard_expires(self):
        import time
        stamp = time.time()
        with patch('server.billboard.tracking.time.time', return_value=stamp):
            self.client.get('/q/BB01', headers=HEADERS)
        with patch('server.billboard.tracking.time.time', return_value=stamp + 601):
            self.client.get('/q/BB01', headers=HEADERS)
        self.assertEqual(2, self.scalar('SELECT SUM(count) FROM openings'))

    def test_global_abuse_limit_does_not_block_redirects(self):
        with db.transaction(self.path) as connection:
            for i in range(12, 23):
                connection.execute('''INSERT INTO ads(code,name,category,phone,message,created_at,updated_at)
                    VALUES (?,?,'Billboard',?,?,?,?)''',
                    (f'BB{i:02}',f'Test {i}',domain.DEFAULT_PHONE,'Test',domain.now().isoformat(),domain.now().isoformat()))
        with patch('server.billboard.tracking.time.time', return_value=1800000000):
            for i in range(1, 23):
                self.assertEqual(302, self.client.get(f'/q/BB{i:02}', headers=HEADERS).status_code)
        self.assertEqual(20, self.scalar('SELECT SUM(count) FROM openings'))

    def test_destination_edit_preserves_qr_and_custom_fallback(self):
        self.login()
        response = self.post('/admin/reklam/1/duzenle', **self.fields(
            code='REJECTED_CHANGE', target_url='https://kuantumsayisalakademi.com/on-kayit/',
            fallback_url='https://kuantumsayisalakademi.com/hakkimizda/'))
        self.assertEqual(302, response.status_code)
        anonymous = self.app.test_client()
        response = anonymous.get('/q/BB01', headers=HEADERS)
        self.assertEqual('https://kuantumsayisalakademi.com/on-kayit/', response.location)
        self.post('/admin/reklam/1/arsiv')
        self.assertEqual('https://kuantumsayisalakademi.com/hakkimizda/', anonymous.get('/q/BB01').location)
        self.assertEqual(1, self.scalar('SELECT SUM(count) FROM openings'))

    def test_backup_removes_guard_data_and_keeps_real_records(self):
        self.client.get('/q/BB01', headers=HEADERS)
        output = Path(self.temp.name) / 'backup.sqlite3'
        script = Path(__file__).resolve().parents[2] / 'scripts/backup_billboard.py'
        result = subprocess.run([sys.executable, str(script), str(self.path), str(output)], capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stderr)
        with db.transaction(output) as connection:
            self.assertEqual(0, connection.execute('SELECT COUNT(*) FROM request_guards').fetchone()[0])
            self.assertEqual(1, connection.execute('SELECT SUM(count) FROM openings').fetchone()[0])
            self.assertEqual(11, connection.execute('SELECT COUNT(*) FROM ads').fetchone()[0])
        self.assertEqual(0o600, output.stat().st_mode & 0o777)

    def test_detail_csv_scope_and_nonempty_charts_render(self):
        self.login()
        with db.transaction(self.path) as connection:
            connection.execute('INSERT INTO openings VALUES (1,?,5)', (domain.now().strftime('%Y-%m-%dT%H'),))
        response = self.client.get('/admin/reklam/1')
        self.assertEqual(200, response.status_code)
        self.assertIn('<rect x=', response.get_data(as_text=True))
        content = self.client.get('/admin/reklam/istatistikler.csv?ad_id=1').get_data(as_text=True)
        self.assertIn('BB01', content)
        self.assertNotIn('BB02', content)

    def test_production_secrets_and_secure_cookie(self):
        with self.assertRaises(RuntimeError):
            create_app(dict(SECRET_KEY='REPLACE_WITH_RANDOM_SECRET_64_HEX_CHARS', TRACKING_SECRET='t'*48))
        app = create_app(dict(SECRET_KEY='s'*48, TRACKING_SECRET='t'*48))
        response = app.test_client().get('/admin/login', base_url='https://kuantumsayisalakademi.com')
        cookie = response.headers['Set-Cookie']
        for flag in ('Secure', 'HttpOnly', 'SameSite=Lax'):
            self.assertIn(flag, cookie)


if __name__=='__main__':
    unittest.main()
