"""Local print assets: vector SVG/PDF and integer-module high-resolution PNG."""
import csv
import io
import json
import unicodedata
import re
import zipfile
import qrcode
from PIL import Image, ImageDraw
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor


def filename(ad):
    text = unicodedata.normalize('NFKD', ad['name'].translate(str.maketrans('ıİşŞğĞ', 'iIsSgG'))).encode('ascii','ignore').decode()
    return ad['code'] + '-' + (re.sub('[^a-zA-Z0-9]+','-',text).strip('-') or 'reklam')


def matrix(url):
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_Q, border=4, box_size=1)
    qr.add_data(url)
    qr.make(fit=True)
    return qr.get_matrix()


def render(url, extension, color='#0E2A3F'):
    grid = matrix(url)
    size = len(grid)
    if color not in ('#0E2A3F', '#000000'):
        raise ValueError('Geçersiz QR rengi.')
    if extension == 'svg':
        path = ' '.join(f'M{x} {y}h1v1h-1z' for y,row in enumerate(grid) for x,on in enumerate(row) if on)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="300mm" height="300mm" viewBox="0 0 {size} {size}" shape-rendering="crispEdges">'
                f'<rect width="{size}" height="{size}" fill="white"/><path fill="{color}" d="{path}"/></svg>').encode()
    output = io.BytesIO()
    if extension == 'png':
        module = max(1, (3000 + size - 1) // size)
        image = Image.new('RGB', (size*module,size*module), 'white')
        draw = ImageDraw.Draw(image)
        for y,row in enumerate(grid):
            for x,on in enumerate(row):
                if on:
                    draw.rectangle((x*module,y*module,(x+1)*module-1,(y+1)*module-1), fill=color)
        image.save(output, format='PNG', dpi=(300,300))
    elif extension == 'pdf':
        side = 300 / 25.4 * 72
        pdf = canvas.Canvas(output, pagesize=(side, side))
        pdf.setTitle(url)
        pdf.setFillColor(HexColor('#FFFFFF'))
        pdf.rect(0,0,side,side,fill=1,stroke=0)
        pdf.setFillColor(HexColor(color))
        unit = side/size
        for y,row in enumerate(grid):
            for x,on in enumerate(row):
                if on:
                    pdf.rect(x*unit, side-(y+1)*unit, unit, unit, fill=1, stroke=0)
        pdf.showPage()
        pdf.save()
    else:
        raise ValueError('Desteklenmeyen QR formatı.')
    return output.getvalue()


def csv_bytes(rows):
    output = io.StringIO(newline='')
    writer = csv.writer(output)
    for row in rows:
        # Prevent spreadsheet formula execution in staff-controlled fields.
        writer.writerow(["'"+str(v) if str(v).lstrip().startswith(('=','+','-','@')) else v for v in row])
    return ('\ufeff' + output.getvalue()).encode('utf-8')


def bundle(ads, base_url, color='#0E2A3F'):
    output = io.BytesIO()
    manifest = []
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as archive:
        for ad in ads:
            url = base_url + '/q/' + ad['code']
            for extension in ('svg','png','pdf'):
                archive.writestr(extension+'/'+filename(ad)+'.'+extension,render(url,extension,color))
            manifest.append([ad['code'],ad['name'],url])
        archive.writestr('billboard-links.csv', csv_bytes([['Reklam kodu','Reklam adı','Kalıcı bağlantı']]+manifest))
        archive.writestr('DURUM.txt','CANLI DOGRULAMA BEKLIYOR. Baskiya hazir olarak isaretlenmemistir.\nQR icinde kalici domain baglantisi vardir.\n')
    return output.getvalue(), manifest
