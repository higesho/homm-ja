# Noto Serif JP (OFL) -> static instance subset to the given characters (+ ASCII, Latin-1, kana, JIS symbols)
#   make_font(chars) -> TTF bytes, family "H6JP Serif"
import io, os
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools import subset
SRC = r'C:\Windows\Fonts\NotoSerifJP-VF.ttf'
FAMILY = 'H6JP Serif'
# Noto Serif JP（Windows 付属の 2.002）に無い字（岸 U+5CB8 など）は Corporate Yawamin ver3（OFL）から足す
FALLBACK = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'font', 'Corporate-Yawamin-ver3.otf')

def base_chars(level1=False):
    s = set(chr(c) for c in range(0x20, 0x7f)) | set(chr(c) for c in range(0xa0, 0x180))
    s |= set('‐–—―‘’“”…•′″※←→↑↓')
    extra = bytearray()
    rows = list(range(0xa1, 0xa9)) + (list(range(0xb0, 0xd0)) if level1 else [])
    for a in rows:
        for b in range(0xa1, 0xff): extra += bytes([a, b])
    for i in range(0, len(extra), 2):
        try: s.add(extra[i:i + 2].decode('euc_jp'))
        except UnicodeDecodeError: pass
    return s

def make_font(chars, weight=600):
    f = TTFont(SRC)
    f = instancer.instantiateVariableFont(f, {'wght': weight})
    opt = subset.Options()
    opt.name_IDs = ['*']; opt.name_languages = ['*']; opt.notdef_outline = True; opt.hinting = False
    opt.layout_features = ['kern', 'palt'] and []; opt.drop_tables += ['DSIG']
    s = subset.Subsetter(opt)
    s.populate(unicodes=sorted(ord(c) for c in chars))
    s.subset(f)
    # Scaleform puts the baseline at the hhea ascent: Noto's 1.151/0.286 em pushed the text down and cut the descenders
    # of the fixed-height Fontin fields (0.8/0.2 em). Use the CJK top 0.88; descent 0.23 so wrapped lines do not touch.
    asc, desc = int(os.environ.get('H6JP_ASC', '880')), int(os.environ.get('H6JP_DESC', '230'))
    h = f['hhea']; h.ascent, h.descent, h.lineGap = asc, -desc, 0
    o = f['OS/2']; o.sTypoAscender, o.sTypoDescender, o.sTypoLineGap = asc, -desc, 0; o.usWinAscent, o.usWinDescent = asc, desc
    for rec in f['name'].names:
        if rec.nameID in (1, 4, 16): rec.string = FAMILY
        elif rec.nameID == 6: rec.string = FAMILY.replace(' ', '')
    add_missing(f, chars)
    b = io.BytesIO(); f.save(b)
    return b.getvalue()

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
