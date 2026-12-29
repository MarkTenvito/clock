"""Rebuild ../index.html from template.html, embedding the font and logo.

    python3 source/build.py

index.html stays one self-contained file: no other downloads, so it can be
copied anywhere (a media server, a USB stick) and still work.
"""
import base64
import pathlib

here = pathlib.Path(__file__).resolve().parent


def b64(name):
    return base64.b64encode((here / name).read_bytes()).decode('ascii')


page = (here / 'template.html').read_text(encoding='utf-8')
page = page.replace('{{FONT}}', b64('clock-sans.woff2'))
page = page.replace('{{LOGO}}', b64('logo-white.png'))
assert '{{' not in page, 'a placeholder was left in the page'
(here.parent / 'index.html').write_text(page, encoding='utf-8')
print('index.html: %d bytes' % len(page.encode('utf-8')))
