# Translations that depend on where a string is used, not only on its English text (text/keyfix.json):
#   "set": [{"key": K, "en": E, "ja": J, "sec": optional substring of the section header}]
#       a line whose key is K and whose English is E gets J instead of ja.json's translation of E
#   "add": [{"file": F, "sec": S, "key": K, "ja": J}]
#       a line the INT file lacks (the game then shows the package's built-in English); written to F.JPN under S
# Used by build.py (the plain game) and modloc.py (UCP / Heroes 7.5 Mod).
import os, json
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
_P = os.path.join(ROOT, 'text', 'keyfix.json')
KF = json.load(open(_P, encoding='utf-8')) if os.path.exists(_P) else {}

def get(sec, key, en, ja):
    for r in KF.get('set', []):
        if r['key'] == key and r['en'] == en and r.get('sec', '') in sec:
            return r['ja']
    return ja

def extra(fn, sec_seen):
    """lines to add to file fn (INT file name without extension): {section: [(key, ja)]} for sections in sec_seen"""
    out = {}
    for r in KF.get('add', []):
        if r['file'].lower() == fn.lower() and r['sec'] in sec_seen:
            out.setdefault(r['sec'], []).append((r['key'], r['ja']))
    return out
