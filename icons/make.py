"""The app's logo (owner's pick, Dec 31 2026: „D7“): W and Q on a diver's bezel, the hour hand at 12, the minute hand at 3, a seconds hand.
Writes logo.svg and the Home Screen icons in every accent colour. Run: python3 icons/make.py (headless Chrome of the tests, Inter Bold for the two letters)."""
import os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H); sys.path.insert(0, os.path.join(R, 'tests'))
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from playwright.sync_api import sync_playwright
from lib import launch

def glyph(c, y, size=122, font='/usr/share/fonts/opentype/inter/Inter-Bold.otf'):
    """the outline of a letter, centred at (512, y)"""
    f = TTFont(font); g = f.getGlyphSet(); n = f.getBestCmap()[ord(c)]; k = size / f['head'].unitsPerEm; p = SVGPathPen(g, ntos=lambda v: ('%.1f' % v).rstrip('0').rstrip('.'))
    g[n].draw(TransformPen(p, (k, 0, 0, -k, 512 - g[n].width * k / 2, y + f['OS/2'].sCapHeight * k / 2))); return p.getCommands()

PARTS = dict(ring='<circle cx="512" cy="512" r="326" fill="none" stroke="INK" stroke-width="132"/>',
             bezel=f'<path fill="BG" d="{glyph("W", 186)}{glyph("Q", 838)}M150 499h72v26h-72zM802 499h72v26h-72z"/>',
             hands='<path fill="INK" d="M490 384a22 22 0 0 1 44 0v128h-44zM512 495h197a17 17 0 0 1 0 34H512z"/>', seconds='<path fill="INK" d="M504 306a8 8 0 0 1 16 0v206h-16zM500 512h24v70a12 12 0 0 1-24 0z"/>',
             hub='<circle cx="512" cy="512" r="38" fill="INK"/><circle cx="512" cy="512" r="13" fill="BG"/>')
def logo(bg, ink):
    s = PARTS['ring'] + PARTS['bezel'] + PARTS['hands'] + f'<g transform="rotate(225 512 512)">{PARTS["seconds"]}</g>' + PARTS['hub']
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024"><rect width="1024" height="1024" fill="BG"/>{s}</svg>'.replace('INK', ink).replace('BG', bg)

if __name__ == '__main__':
    acc = re.findall(r"\['(\w+)','\w+','#\w+','#\w+','#\w+','(#\w+)','(#\w+)'\]", re.search(r'const ACCENTS=(.*?);\n', open(os.path.join(R, 'index.html')).read())[1])
    assert len(acc) == 8, acc
    open(os.path.join(H, 'logo.svg'), 'w').write(logo(*acc[0][1:]) + '\n')
    jobs = [(f'icons/apple-touch-icon-{n}.png', 180, bg, ink) for n, bg, ink in acc] + [(f, s, *acc[0][1:]) for f, s in (('apple-touch-icon.png', 180), ('icon-192.png', 192), ('icon-512.png', 512))]
    with sync_playwright() as p:
        b = launch(p)
        for f, s, bg, ink in jobs:
            pg = b.new_page(viewport=dict(width=s, height=s)); pg.set_content(f'<style>*{{margin:0}}svg{{display:block;width:{s}px;height:{s}px}}</style>' + logo(bg, ink)); pg.screenshot(path=os.path.join(R, f)); pg.close()
        b.close()
