"""Authenticated billboard management and cache-free permanent redirects."""
import io
import os
import secrets
import sqlite3
import warnings
from datetime import timedelta, date
from functools import wraps
from pathlib import Path
from urllib.parse import urlsplit
import click
from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   send_file, session, url_for, jsonify)
from PIL import Image, ImageOps, UnidentifiedImageError
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import check_password_hash, generate_password_hash
from . import analytics, db, domain, qr, tracking


def create_app(overrides=None):
    app = Flask(__name__, static_url_path='/reklam-assets')
    data_dir = Path(os.environ.get('BILLBOARD_DATA_DIR', '/var/lib/kuantum-billboard'))
    app.config.from_mapping(
        SECRET_KEY=os.environ.get('BILLBOARD_SECRET_KEY'),
        TRACKING_SECRET=os.environ.get('BILLBOARD_TRACKING_SECRET'),
        DATABASE=str(data_dir/'billboard.sqlite3'), UPLOAD_FOLDER=str(data_dir/'uploads'),
        BASE_URL='https://kuantumsayisalakademi.com',
        FALLBACK_URL='https://kuantumsayisalakademi.com/iletisim/',
        ALLOWED_TARGET_HOSTS=set(os.environ.get('BILLBOARD_ALLOWED_HOSTS',
            'kuantumsayisalakademi.com,wa.me').split(',')),
        SESSION_COOKIE_NAME='kuantum_reklam', SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SECURE=True, SESSION_COOKIE_SAMESITE='Lax',
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8), SESSION_REFRESH_EACH_REQUEST=False,
        MAX_CONTENT_LENGTH=10*1024*1024, MAX_FORM_MEMORY_SIZE=128*1024,
        MAX_FORM_PARTS=50, TRUSTED_HOSTS=['kuantumsayisalakademi.com','localhost','127.0.0.1'],
    )
    if overrides:
        app.config.update(overrides)
    for key in ('SECRET_KEY','TRACKING_SECRET'):
        if not app.config[key] or len(app.config[key]) < 32 or app.config[key].startswith('REPLACE_'):
            raise RuntimeError(key + ' en az 32 karakter olmalı; sunucu ortam değişkenini ayarlayın.')
    app.config['OWN_HOST'] = urlsplit(app.config['BASE_URL']).hostname
    app.config['ALLOWED_TARGET_HOSTS'] = {h.strip() for h in app.config['ALLOWED_TARGET_HOSTS']}
    domain.safe_url(app.config['FALLBACK_URL'], app.config['ALLOWED_TARGET_HOSTS'], app.config['OWN_HOST'])
    if os.environ.get('BILLBOARD_TRUST_PROXY') == '1':
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=0)
    app.teardown_appcontext(db.close_db)

    def csrf_token():
        if 'csrf' not in session:
            session['csrf'] = secrets.token_urlsafe(32)
        return session['csrf']

    app.jinja_env.globals.update(csrf_token=csrf_token, categories=domain.CATEGORIES,
                                base_url=app.config['BASE_URL'], today=lambda: domain.now().date().isoformat())
    app.jinja_env.filters['money'] = lambda value: f'{value:,.2f} ₺' if value is not None else '—'
    app.jinja_env.filters['percent'] = lambda value: f'%{value:.1f}' if value is not None else '—'

    @app.before_request
    def protect():
        g.user = None
        # Public redirects avoid sessions and DB authentication lookups entirely.
        if request.path.startswith('/q/'):
            return
        if session.get('uid'):
            g.user = db.get_db().execute('SELECT id,username,role,auth_version FROM users WHERE id=?', (session['uid'],)).fetchone()
            if not g.user or g.user['auth_version'] != session.get('version'):
                g.user = None
                session.clear()
        if request.method == 'POST':
            token = request.form.get('csrf', '')
            if not token or not secrets.compare_digest(token, session.get('csrf', '')):
                abort(400, 'Oturum doğrulaması başarısız; sayfayı yenileyin.')

    @app.after_request
    def security_headers(response):
        response.headers['Cache-Control'] = 'no-store, no-cache, max-age=0, must-revalidate'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'no-referrer'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
        response.headers['Permissions-Policy'] = 'geolocation=(), camera=(), microphone=()'
        if request.is_secure:
            response.headers['Strict-Transport-Security'] = 'max-age=31536000'
        return response

    def authorized(write=False):
        def decorator(view):
            @wraps(view)
            def wrapped(*args, **kwargs):
                if not g.user:
                    return redirect(url_for('login'))
                if write and g.user['role'] != 'admin':
                    abort(403)
                return view(*args, **kwargs)
            return wrapped
        return decorator

    def ad_or_404(ad_id):
        ad = db.get_db().execute('SELECT * FROM ads WHERE id=?', (ad_id,)).fetchone()
        if not ad:
            abort(404)
        return dict(ad)

    def fallback_url():
        row = db.get_db().execute("SELECT value FROM settings WHERE key='fallback_url'").fetchone()
        return row[0] if row else app.config['FALLBACK_URL']

    def options():
        return dict(campaigns=db.get_db().execute('SELECT * FROM campaigns ORDER BY name').fetchall(),
                    locations=[r[0] for r in db.get_db().execute("SELECT DISTINCT location FROM ads WHERE location!='' ORDER BY location")])

    def stats(ad_id=None):
        try:
            return analytics.report(db.get_db(), request.args, ad_id)
        except ValueError as error:
            abort(400, str(error))

    @app.route('/q/<code>', methods=['GET','HEAD'])
    def short_link(code):
        if not domain.CODE.fullmatch(code):
            abort(404)
        try:
            ad = db.get_db().execute('SELECT * FROM ads WHERE code=?', (code,)).fetchone()
            if not ad:
                abort(404)
            target = domain.destination(ad, fallback_url(), app.config)
        except (sqlite3.Error, ValueError):
            app.logger.error('QR destination lookup failed')
            return redirect(app.config['FALLBACK_URL'], code=302)
        # Signed admin/viewer sessions do not count; no query parameter can bypass tracking.
        if tracking.eligible(request) and not session.get('uid') and domain.is_active(ad):
            try:
                tracking.record_opening(app.config, ad['id'], request)
            except (sqlite3.Error, OSError):
                app.logger.error('QR opening could not be recorded')
        response = redirect(target, code=302)
        response.headers['X-QR-Code'] = ad['code']
        return response

    @app.route('/admin/login', methods=['GET','POST'])
    def login():
        if request.method == 'POST':
            if tracking.login_throttled(app.config, request):
                abort(429, 'Çok fazla giriş denemesi. 15 dakika sonra tekrar deneyin.')
            # Count every attempt, including successful logins, to bound hash computations.
            tracking.login_throttled(app.config, request, increment=True)
            user = db.get_db().execute('SELECT * FROM users WHERE username=?', (request.form.get('username','')[:120],)).fetchone()
            password = request.form.get('password','')[:1024]
            checked = check_password_hash(user['password_hash'] if user else app.config['DUMMY_HASH'], password)
            if user and checked:
                session.clear()
                session.update(uid=user['id'], version=user['auth_version'])
                session.permanent = True
                return redirect(url_for('overview'))
            flash('Kullanıcı adı veya parola hatalı.', 'error')
        return render_template('login.html')

    @app.post('/admin/logout')
    @authorized()
    def logout():
        session.clear()
        return redirect(url_for('login'))

    @app.get('/admin/')
    @app.get('/admin/reklam/')
    @authorized()
    def overview():
        return render_template('dashboard.html', title='Genel Bakış', report=stats(), **options())

    @app.get('/admin/reklam/istatistikler')
    @authorized()
    def statistics():
        return render_template('dashboard.html', title='Reklam İstatistikleri', report=stats(), **options())

    @app.get('/admin/reklam/qr')
    @authorized()
    def ads_list():
        return render_template('ads.html', title='QR Kodlarım', report=stats(), **options())

    def save_image():
        upload = request.files.get('image')
        if not upload or not upload.filename:
            return None
        try:
            with warnings.catch_warnings():
                warnings.simplefilter('error', Image.DecompressionBombWarning)
                with Image.open(upload.stream) as image:
                    if image.format not in ('JPEG','PNG','WEBP') or image.width*image.height > 25_000_000:
                        raise ValueError('Yalnızca JPG, PNG, WebP ve en fazla 25 megapiksel görsel yükleyin.')
                    image = ImageOps.exif_transpose(image).convert('RGB')
                    image.thumbnail((2000,2000))
                    output = io.BytesIO()
                    image.save(output, format='WEBP', quality=85)
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
            raise ValueError('Görsel okunamadı veya güvenli boyut sınırını aşıyor.') from error
        folder = Path(app.config['UPLOAD_FOLDER'])
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        name = secrets.token_hex(16) + '.webp'
        (folder/name).write_bytes(output.getvalue())
        return name

    @app.route('/admin/reklam/yeni', methods=['GET','POST'])
    @app.route('/admin/reklam/<int:ad_id>/duzenle', methods=['GET','POST'])
    @authorized(write=True)
    def edit_ad(ad_id=None):
        ad = ad_or_404(ad_id) if ad_id else dict(phone=domain.DEFAULT_PHONE, message=domain.DEFAULT_MESSAGE,
            append_code=1, active=1, cost_cents=0, category='Billboard')
        if request.method == 'POST':
            try:
                fields = domain.validate_ad(request.form, app.config)
                if fields['campaign_id'] and not db.get_db().execute('SELECT 1 FROM campaigns WHERE id=?', (fields['campaign_id'],)).fetchone():
                    raise ValueError('Kampanya bulunamadı.')
                code = ad.get('code') or request.form.get('code','').strip().upper()
                if not domain.CODE.fullmatch(code):
                    raise ValueError('Kod 2–32 büyük harf, rakam, tire veya alt çizgi içermeli.')
                if not ad_id and db.get_db().execute('SELECT 1 FROM ads WHERE code=?', (code,)).fetchone():
                    raise ValueError('Bu kalıcı kod daha önce kullanılmış; yeni bir kod seçin.')
                image = save_image()
                if image:
                    fields['image'] = image
                fields['updated_at'] = domain.now().isoformat()
                connection = db.get_db()
                with connection:
                    if ad_id:
                        query = ','.join(key+'=?' for key in fields)
                        connection.execute('UPDATE ads SET '+query+' WHERE id=?', list(fields.values())+[ad_id])
                    else:
                        fields.update(code=code, created_at=fields['updated_at'])
                        cursor = connection.execute('INSERT INTO ads ('+','.join(fields)+') VALUES ('+','.join('?' for _ in fields)+')', list(fields.values()))
                        ad_id = cursor.lastrowid
                flash('Reklam kaydedildi.', 'success')
                return redirect(url_for('ad_detail',ad_id=ad_id))
            except (ValueError, sqlite3.IntegrityError) as error:
                flash(str(error) if isinstance(error,ValueError) else 'Kod veya kampanya bilgisi geçersiz.', 'error')
                ad.update(request.form.to_dict())
                # Keep permanent identity from the stored row on validation errors.
                if ad_id:
                    ad['code'] = ad_or_404(ad_id)['code']
        return render_template('edit.html', title='Reklamı Düzenle' if ad_id else 'Yeni QR Oluştur', ad=ad, **options())

    @app.get('/admin/reklam/<int:ad_id>')
    @authorized()
    def ad_detail(ad_id):
        ad = ad_or_404(ad_id)
        current_conversion = db.get_db().execute(
            'SELECT messages,calls,meetings,registrations FROM conversions WHERE ad_id=? AND day=?',
            (ad_id, domain.now().date().isoformat())).fetchone()
        return render_template('detail.html', title=ad['name'], ad=ad, report=stats(ad_id),
            destination=domain.destination(ad, fallback_url(), app.config),
            current_conversion=current_conversion or dict(messages=0,calls=0,meetings=0,registrations=0),
            conversion_rows=db.get_db().execute('SELECT * FROM conversions WHERE ad_id=? ORDER BY day DESC LIMIT 30',(ad_id,)).fetchall(), **options())

    @app.post('/admin/reklam/<int:ad_id>/arsiv')
    @authorized(write=True)
    def archive_ad(ad_id):
        ad = ad_or_404(ad_id)
        with db.get_db() as connection:
            connection.execute('UPDATE ads SET archived=?,updated_at=? WHERE id=?',
                               (1-ad['archived'],domain.now().isoformat(),ad_id))
        return redirect(url_for('ad_detail',ad_id=ad_id))

    @app.post('/admin/reklam/<int:ad_id>/cogalt')
    @authorized(write=True)
    def duplicate_ad(ad_id):
        ad = ad_or_404(ad_id)
        code = request.form.get('code','').strip().upper()
        if not domain.CODE.fullmatch(code):
            abort(400, 'Yeni ve benzersiz bir kod girin.')
        ad.pop('id')
        ad.update(code=code,name=ad['name']+' (Kopya)',active=0,archived=0,cost_cents=0,
                  created_at=domain.now().isoformat(),updated_at=domain.now().isoformat())
        try:
            with db.get_db() as connection:
                cursor = connection.execute('INSERT INTO ads ('+','.join(ad)+') VALUES ('+','.join('?' for _ in ad)+')', list(ad.values()))
        except sqlite3.IntegrityError:
            abort(400, 'Kod daha önce kullanılmış.')
        flash('Kopya pasif ve sıfır maliyetle oluşturuldu; açılış ve dönüşümler kopyalanmadı.', 'success')
        return redirect(url_for('edit_ad',ad_id=cursor.lastrowid))

    @app.route('/admin/reklam/<int:ad_id>/donusum', methods=['GET', 'POST'])
    @authorized(write=True)
    def conversions(ad_id):
        ad_or_404(ad_id)
        try:
            source = request.args if request.method == 'GET' else request.form
            day = date.fromisoformat(source.get('day',''))
            if day > domain.now().date():
                raise ValueError()
            if request.method == 'GET':
                row = db.get_db().execute('SELECT messages,calls,meetings,registrations FROM conversions WHERE ad_id=? AND day=?',
                                          (ad_id, day.isoformat())).fetchone()
                return jsonify(dict(row) if row else dict(messages=0,calls=0,meetings=0,registrations=0))
            values = [int(request.form.get(key,'0')) for key in ('messages','calls','meetings','registrations')]
            if any(v < 0 or v > 1_000_000 for v in values):
                raise ValueError()
        except ValueError:
            abort(400,'Geçerli geçmiş/bugün tarihi ve sıfır veya pozitif tam sayılar girin.')
        with db.get_db() as connection:
            connection.execute('''INSERT INTO conversions(ad_id,day,messages,calls,meetings,registrations)
                VALUES (?,?,?,?,?,?) ON CONFLICT(ad_id,day) DO UPDATE SET messages=excluded.messages,
                calls=excluded.calls,meetings=excluded.meetings,registrations=excluded.registrations''',
                [ad_id,day.isoformat()]+values)
        flash('Seçilen günün gerçek dönüşüm toplamları kaydedildi. Önceki değerler güncellendi.', 'success')
        return redirect(url_for('ad_detail',ad_id=ad_id))

    @app.route('/admin/reklam/<int:ad_id>/test', methods=['GET', 'POST'])
    @authorized()
    def test_target(ad_id):
        return redirect(domain.destination(ad_or_404(ad_id),fallback_url(),app.config), code=302)

    @app.get('/admin/reklam/gorsel/<name>')
    @authorized()
    def image(name):
        import re
        if not re.fullmatch('[a-f0-9]{32}\\.webp',name):
            abort(404)
        from flask import send_from_directory
        return send_from_directory(app.config['UPLOAD_FOLDER'],name)

    @app.get('/admin/reklam/<int:ad_id>/qr.<extension>')
    @authorized()
    def download_qr(ad_id,extension):
        if extension not in ('svg','png','pdf'):
            abort(404)
        ad = ad_or_404(ad_id)
        color = '#000000' if request.args.get('color')=='black' else '#0E2A3F'
        content = qr.render(app.config['BASE_URL']+'/q/'+ad['code'],extension,color)
        return send_file(io.BytesIO(content),mimetype={'svg':'image/svg+xml','png':'image/png','pdf':'application/pdf'}[extension],
            as_attachment=request.args.get('preview')!='1',download_name=qr.filename(ad)+'.'+extension)

    @app.get('/admin/reklam/toplu.zip')
    @authorized()
    def download_zip():
        content,_ = qr.bundle(stats()['ads'],app.config['BASE_URL'], '#000000' if request.args.get('color')=='black' else '#0E2A3F')
        return send_file(io.BytesIO(content),mimetype='application/zip',as_attachment=True,download_name='kuantum-reklam-qr.zip')

    @app.get('/admin/reklam/istatistikler.csv')
    @authorized()
    def export_csv():
        if request.args.get('ad_id') and request.args.get('ad_id',type=int) is None:
            abort(400, 'Geçersiz reklam kimliği.')
        report = stats(request.args.get('ad_id',type=int))
        rows = [['Kod','Reklam adı','Kalıcı bağlantı','Kampanya','Kategori','Konum','Başlangıç','Bitiş',
                 'Bağlantı açılışı','WhatsApp mesajı (manuel)','Arama (manuel)','Ön görüşme (manuel)',
                 'Kesin kayıt (manuel)','Toplam reklam maliyeti TRY','Mesaja dönüşüm %','Kayıt dönüşüm %','Öğrenci kazanma maliyeti TRY']]
        for ad in report['ads']:
            rows.append([ad['code'],ad['name'],app.config['BASE_URL']+'/q/'+ad['code'],ad['campaign_name'] or '',ad['category'],ad['location'],report['start'],report['end'],ad['openings'],ad['messages'],ad['calls'],ad['meetings'],ad['registrations'],ad['cost_cents']/100,
                         ad['message_rate'] if ad['message_rate'] is not None else '',
                         ad['registration_rate'] if ad['registration_rate'] is not None else '',
                         ad['acquisition_cost'] if ad['acquisition_cost'] is not None else ''])
        return send_file(io.BytesIO(qr.csv_bytes(rows)),mimetype='text/csv; charset=utf-8',as_attachment=True,download_name='reklam-istatistikleri.csv')

    @app.route('/admin/reklam/kampanyalar',methods=['GET','POST'])
    @authorized()
    def campaigns():
        if request.method=='POST':
            if g.user['role']!='admin':
                abort(403)
            try:
                name=request.form.get('name','').strip()
                if not name or len(name)>160:
                    raise ValueError('Kampanya adı 1–160 karakter olmalı.')
                start=domain.date_field(request.form.get('starts_on',''))
                end=domain.date_field(request.form.get('ends_on',''))
                if start and end and start>end:
                    raise ValueError('Kampanya tarihleri geçersiz.')
                notes=request.form.get('notes','').strip()
                if len(notes)>4000:
                    raise ValueError('Notlar en fazla 4000 karakter olabilir.')
                values=(name,start,end,notes,int(request.form.get('active')=='1'))
                with db.get_db() as connection:
                    if request.form.get('id'):
                        connection.execute('UPDATE campaigns SET name=?,starts_on=?,ends_on=?,notes=?,active=? WHERE id=?',values+(int(request.form['id']),))
                    else:
                        connection.execute('INSERT INTO campaigns(name,starts_on,ends_on,notes,active) VALUES (?,?,?,?,?)',values)
                flash('Kampanya kaydedildi. Reklamların tarihleri ve aktif durumu ayrı yönetilir.', 'success')
                return redirect(url_for('campaigns'))
            except (ValueError,sqlite3.IntegrityError) as error:
                flash(str(error) if isinstance(error,ValueError) else 'Kampanya adı kullanılıyor.', 'error')
        return render_template('campaigns.html',title='Kampanyalar', **options())

    @app.route('/admin/reklam/ayarlar',methods=['GET','POST'])
    @authorized(write=True)
    def settings():
        if request.method=='POST':
            try:
                value=domain.safe_url(request.form.get('fallback_url','').strip(),app.config['ALLOWED_TARGET_HOSTS'],app.config['OWN_HOST'])
                if not value:
                    raise ValueError('Yedek hedef boş bırakılamaz.')
                with db.get_db() as connection:
                    connection.execute("INSERT INTO settings(key,value) VALUES ('fallback_url',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(value,))
                flash('Yedek yönlendirme kaydedildi.', 'success')
            except ValueError as error:
                flash(str(error),'error')
        return render_template('settings.html',title='Yönlendirme Ayarları',fallback_url=fallback_url(),hosts=sorted(app.config['ALLOWED_TARGET_HOSTS']))

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(413)
    @app.errorhandler(429)
    def expected_error(error):
        return render_template('error.html',title='İşlem tamamlanamadı',message=error.description),error.code

    @app.errorhandler(500)
    def server_error(error):
        return render_template('error.html',title='Geçici hata',message='İşlem tamamlanamadı. Lütfen tekrar deneyin.'),500

    @app.cli.command('init-db')
    def init_db():
        """Apply additive migrations and idempotently seed BB01–BB11."""
        db.migrate(app.config['DATABASE'])
        domain.seed(db.get_db())
        click.echo('Migration ve ilk 11 reklam hazır; gerçek etkileşim/dönüşüm verisi eklenmedi.')

    @app.cli.command('create-user')
    @click.argument('username')
    @click.option('--role',type=click.Choice(['admin','viewer']),default='admin')
    @click.password_option(confirmation_prompt=True)
    def create_user(username,role,password):
        """Create user or rotate password; existing sessions are revoked."""
        if len(password)<14 or len(password)>1024 or not 1<=len(username)<=120:
            raise click.ClickException('Parola 14–1024, kullanıcı adı 1–120 karakter olmalı.')
        with db.get_db() as connection:
            connection.execute('''INSERT INTO users(username,password_hash,role) VALUES (?,?,?)
                ON CONFLICT(username) DO UPDATE SET password_hash=excluded.password_hash,
                role=excluded.role,auth_version=auth_version+1''',
                (username,generate_password_hash(password,method='pbkdf2:sha256:1000000'),role))
        click.echo('Kullanıcı kaydedildi; mevcut oturumlar iptal edildi.')

    @app.cli.command('prune-guards')
    def prune_guards():
        """Remove expired pseudonymous keys even during periods without traffic."""
        import time
        with db.get_db() as connection:
            count=connection.execute('DELETE FROM request_guards WHERE expires<?',(int(time.time()),)).rowcount
        click.echo(f'{count} süresi dolmuş koruma anahtarı temizlendi.')

    app.config['DUMMY_HASH']=generate_password_hash(secrets.token_urlsafe(32),method='pbkdf2:sha256:1000000')
    return app
