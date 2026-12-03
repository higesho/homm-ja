# Strings stored in the Heroes 7.5 Mod's packages that no INT file (the mod's or the plain game's) localizes:
# the game shows them as stored (English, often French/Polish/Czech). Needs the unpacked mod (work/h75/full, see h75_unpack.py).
#   python tools/h75_missing.py  -> text/h75_missing.json [{pkg, file, sec, key, v}]
# modloc.py h75 build writes JPN lines for those whose text has a translation (new JPN files for packages without any INT).
import sys, os, re, json, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import upkdec, upk
from intfile import ROOT, LOC, read_text, parse

def fstr(d, p):
    n, = struct.unpack_from('<i', d, p); p += 4
    if n == 0: return '', p
    if n > 0: return d[p:p + n - 1].decode('latin1'), p + n
    return d[p:p - n * 2 - 2].decode('utf-16le'), p - n * 2

def props(k, d, p, end, out, prefix=''):
    """tagged properties of one object: StrProperty values and arrays of strings, struct members as a.b"""
    while p < end:
        ni, nn = struct.unpack_from('<ii', d, p)
        if ni < 0 or ni >= len(k.names): return
        name = k.nm(ni, nn); p += 8
        if name == 'None': return
        ti, tn = struct.unpack_from('<ii', d, p); p += 8
        typ = k.nm(ti, tn)
        size, aidx = struct.unpack_from('<ii', d, p); p += 8
        key = prefix + name + ('[%d]' % aidx if aidx else '')
        if typ == 'BoolProperty': p += 1; continue
        if typ == 'StructProperty':
            p += 8
            props(k, d, p, p + size, out, key + '.')
            p += size; continue
        if typ == 'ByteProperty': p += 8
        if typ == 'StrProperty':
            s, _ = fstr(d, p); out.append((key, s))
        elif typ == 'ArrayProperty':
            cnt, = struct.unpack_from('<i', d, p); q = p + 4
            try:
                vals = []
                for i in range(cnt):
                    s, q = fstr(d, q); vals.append(s)
                if q == p + size and cnt > 0 and all(v.isprintable() for v in vals):
                    for i, v in enumerate(vals): out.append(('%s[%d]' % (key, i), v))
            except Exception: pass
        p += size

def main():
    FULL = os.path.join(ROOT, 'work', 'h75', 'full')
    loc = {}; keys = set()
    for base in (os.path.join(FULL, 'Localization'), LOC):
        for root, ds, fs in os.walk(base):
            if not root.upper().endswith('INT'): continue
            for f in fs:
                if not f.lower().endswith('.int'): continue
                s = loc.setdefault(os.path.splitext(f)[0].lower(), set())
                for i, sec, key, v, q, parts in parse(read_text(os.path.join(root, f))):
                    s.add((sec.lower(), key.strip().lower()))
                    keys.add(re.sub(r'\[\d+\]$', '', key.strip()).split('.')[-1].lower())
    res = []
    tmp = os.path.join(ROOT, 'work', 'h75', '_missing.dec')
    for root, ds, fs in os.walk(os.path.join(FULL, 'CookedPC')):
        for f in sorted(fs):
            if not f.lower().endswith(('.upk', '.u')): continue
            fp = os.path.join(root, f)
            try:
                d = upkdec.decompress(open(fp, 'rb').read())
                open(tmp, 'wb').write(d)
                k = upk.Pkg(tmp)
            except Exception as e:
                print('skip', fp, e); continue
            have = loc.get(os.path.splitext(f)[0].lower(), set())
            for e in k.exports:
                if e['size'] <= 0: continue
                out = []
                try: props(k, d, e['off'] + 4, e['off'] + e['size'], out)
                except Exception: pass
                if not out: continue
                sec = '[%s %s]' % (k.opath(e['idx'] + 1), k.clsname(e))
                for key, v in out:
                    kb = re.sub(r'\[\d+\]$', '', key).split('.')[-1].lower()
                    if kb not in keys or not re.search('[A-Za-z]', v): continue
                    if (sec.lower(), key.lower()) in have: continue
                    res.append(dict(pkg=os.path.relpath(fp, FULL).replace(os.sep, '/'), file=os.path.splitext(f)[0], sec=sec, key=key, v=v))
    os.remove(tmp)
    json.dump(res, open(os.path.join(ROOT, 'text', 'h75_missing.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(len(res), 'strings without loc -> text/h75_missing.json')

if __name__ == '__main__':
    main()
