"""Regenerate the 224 opening miniatures and cover from the public offline build."""
import argparse
import base64
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
WEB = ROOT / 'web'

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--channel', help='optional Chromium distribution, e.g. chrome')
    args = parser.parse_args()
    errors = []
    assets = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=args.channel, headless=True, args=['--disable-webgl'])
        page = browser.new_page(viewport={'width':1440, 'height':900}, reduced_motion='reduce')
        page.set_default_timeout(180000)
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.context.set_offline(True)
        page.goto((ROOT.parent / 'docs/Play-v81.html').as_uri())
        page.locator('#waiting').wait_for(state='hidden')
        exports = (WEB / 'exports.js').read_text()
        for name, fn in [('crown', 'exportOpeningCrowns'), ('poster', 'exportPoster')]:
            raw = page.evaluate('()=>{\n' + exports + '\nreturn ' + fn + '();}')
            img = base64.b64decode(raw, validate=True)
            if img[:4] != b'RIFF' or img[8:12] != b'WEBP':
                raise ValueError(f'{name} export did not return WebP')
            assets[name] = img
        browser.close()
    if errors:
        raise RuntimeError(errors)
    for name, data in assets.items():
        (WEB / (name + '.webp')).write_bytes(data)
        print(name, len(data), 'bytes')

if __name__ == '__main__':
    main()
