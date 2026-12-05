# Noto Serif JP (OFL) -> static instance (missing glyphs from Corporate Yawamin), subset to the characters in build/tr.bin (plus kana/symbols)
# -> build/h4jp_font.ttf (resource H4JP/2, family "H4JP Serif")
import os, sys
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools import subset
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SRC = r'C:\Windows\Fonts\NotoSerifJP-VF.ttf'
WEIGHT = 600
# Noto Serif JP（Windows 付属の 2.002）に無い字（岸 U+5CB8 など）は Corporate Yawamin ver3（OFL）から足す
FALLBACK = os.path.join(ROOT, 'font', 'Corporate-Yawamin-ver3.otf')

def euc_chars(blob):
    out = set(); i = 0
    while i < len(blob) - 1:
        a, b = blob[i], blob[i + 1]
        if 0xa1 <= a <= 0xfe and 0xa1 <= b <= 0xfe:
            try: out.add(bytes([a, b]).decode('euc_jp'))
            except UnicodeDecodeError: pass
            i += 2
        else: i += 1
    return out

def main():
    p = os.path.join(ROOT, 'build', 'tr.bin')
    blob = open(p, 'rb').read() if os.path.exists(p) else b''
    chars = euc_chars(blob)
    # the byte scan above can lose characters after a single Latin-1 byte (for example 0xA9 for the copyright sign);
    # also take every character of the translations themselves, as make_tr encodes them
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import json, make_tr
    jp = os.path.join(ROOT, 'text', 'ja.json')
    if os.path.exists(jp):
        for en, ja in json.load(open(jp, encoding='utf-8')).items():
            if ja and ja != en: chars |= {c for c in make_tr.norm(ja) if ord(c) >= 0x80 and c not in make_tr.RAW}
    extra = bytearray()
    for a in range(0xa1, 0xa9):            # JIS rows 1-8: symbols, kana, greek, cyrillic, box
        for b in range(0xa1, 0xff): extra += bytes([a, b])
    if len(sys.argv) > 1 and sys.argv[1] == 'level1':
        for a in range(0xb0, 0xd0):
            for b in range(0xa1, 0xff): extra += bytes([a, b])
    chars |= euc_chars(bytes(extra))
    print('chars', len(chars))
    f = TTFont(SRC)
    f = instancer.instantiateVariableFont(f, {'wght': WEIGHT})
    opt = subset.Options()
    opt.name_IDs = ['*']; opt.name_languages = ['*']; opt.notdef_outline = True; opt.hinting = False
    opt.layout_features = []; opt.drop_tables += ['DSIG']
    s = subset.Subsetter(opt)
    s.populate(unicodes=[ord(c) for c in chars])
    s.subset(f)
    for rec in f['name'].names:
        if rec.nameID in (1, 4, 16): rec.string = 'H4JP Serif'
        elif rec.nameID == 6: rec.string = 'H4JPSerif'
    add_missing(f, chars)
    out = os.path.join(ROOT, 'build', 'h4jp_font.ttf')
    f.save(out)
    print(os.path.getsize(out), 'bytes')

def add_missing(f, chars):
    """copy glyphs the source font lacks from FALLBACK (cubic CFF -> quadratic glyf)"""
    from fontTools.pens.cu2quPen import Cu2QuPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    cmap = f.getBestCmap()
    miss = sorted(ord(c) for c in chars if ord(c) not in cmap and ord(c) > 0x7f)
    if not miss: return
    fb = TTFont(FALLBACK)
    fcm = fb.getBestCmap(); gs = fb.getGlyphSet()
    scale = f['head'].unitsPerEm / fb['head'].unitsPerEm
    order = f.getGlyphOrder()
    added = []
    for u in miss:
        if u not in fcm: print('  no glyph anywhere for', hex(u)); continue
        src = fcm[u]; name = 'uni%04X' % u
        tp = TTGlyphPen(None)
        gs[src].draw(Cu2QuPen(tp, 1.0, reverse_direction=True))
        g = tp.glyph()
        if scale != 1: g.coordinates.scale((scale, scale))
        f['glyf'][name] = g
        adv = round(fb['hmtx'][src][0] * scale)
        upm = f['head'].unitsPerEm
        if adv < upm:   # proportional advance in the fallback: centre it in a full em like Noto
            g.coordinates.translate(((upm - adv) // 2, 0)); adv = upm
        g.recalcBounds(f['glyf'])
        f['hmtx'][name] = (adv, g.xMin if hasattr(g, 'xMin') else 0)
        if 'vmtx' in f:
            va, tsb = fb['vmtx'][src] if 'vmtx' in fb else (f['head'].unitsPerEm, 0)
            f['vmtx'][name] = (round(va * scale), round(tsb * scale))
        if name not in order: order.append(name)
        for t in f['cmap'].tables:
            if t.format in (4, 12) and t.isUnicode(): t.cmap[u] = name
        added.append(chr(u))
    f.setGlyphOrder(order); f['glyf'].glyphOrder = order
    print('  from fallback:', ''.join(added))

if __name__ == '__main__':
    main()
