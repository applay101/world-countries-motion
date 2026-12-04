"""Search the whole visual library in words and get ids ready to paste into a script.

    python3 pipeline/find_asset.py "red passport"            # best 15 matches of every kind
    python3 pipeline/find_asset.py "camel desert" --kind broll
    python3 pipeline/find_asset.py "fire" --kind anim --n 5

Kinds: sticker (lib:...), broll (footage clip ids), 3d (fluent-3d:...), anim (anim:... animated emoji), flat (fluent-emoji-flat:...).
Sources: library/catalog.json (captions written by radar/caption_library.py), library/broll/index.json (queries, tags),
library/fluent-3d/index.json, library/animated-emoji/index.json, and the flat emoji names in node_modules when installed.
"""
import argparse, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L = lambda *p: os.path.join(ROOT, 'library', *p)


def words(s):
    return [w[:-1] if len(w) > 3 and w.endswith('s') and not w.endswith('ss') else w for w in re.findall(r'[a-z0-9]+', s.lower())]


def load():
    out = []  # (id, kind, text)
    cat = json.load(open(L('catalog.json'))) if os.path.exists(L('catalog.json')) else {}
    for iid, x in cat.items():
        if x.get('kind') == 'sticker':
            out.append((iid, 'sticker', x.get('caption', '') + ' ' + ' '.join(x.get('tags', [])) + ' ' + iid))
    stk = json.load(open(L('stickers', 'index.json'))) if os.path.exists(L('stickers', 'index.json')) else {}
    cats = stk.get('categories', {})
    for name, c in (stk.get('icons') or {}).items():
        if 'lib:' + name not in cat:
            out.append(('lib:' + name, 'sticker', f'{c} {cats.get(c, "")} {name}'))
    for e in (json.load(open(L('broll', 'index.json'))) if os.path.exists(L('broll', 'index.json')) else []):
        c = cat.get('broll:' + e['id'], {})
        out.append((e['id'], 'broll', ' '.join([e.get('query', ''), c.get('caption', ''), ' '.join(c.get('tags', [])), ' '.join(e.get('tags', []))])))
    for n in (json.load(open(L('fluent-3d', 'index.json'))) if os.path.exists(L('fluent-3d', 'index.json')) else []):
        out.append(('fluent-3d:' + n, '3d', n.replace('-', ' ')))
    for n, x in (json.load(open(L('animated-emoji', 'index.json'))) if os.path.exists(L('animated-emoji', 'index.json')) else {}).items():
        out.append(('anim:' + n, 'anim', n.replace('-', ' ') + ' ' + ' '.join(x.get('tags', []))))
    flat = os.path.join(ROOT, 'node_modules', '@iconify-json', 'fluent-emoji-flat', 'icons.json')
    if os.path.exists(flat):
        for n in json.load(open(flat))['icons']:
            out.append(('fluent-emoji-flat:' + n, 'flat', n.replace('-', ' ')))
    return out


def search(q, kind=None, n=15):
    qw = words(q)
    res = []
    for iid, k, text in load():
        if kind and k != kind:
            continue
        tw = words(text)
        if not tw:
            continue
        s = sum(3 if w in tw[:4] else 2 for w in qw if w in tw) + sum(0.5 for w in qw for t in tw if w != t and (w in t or t in w) and len(w) > 3 and len(t) > 3)
        if s:
            res.append((s - len(tw) * 0.01, iid, k, text[:90]))
    res.sort(reverse=True)
    return res[:n]


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('query')
    ap.add_argument('--kind', choices=['sticker', 'broll', '3d', 'anim', 'flat'])
    ap.add_argument('--n', type=int, default=15)
    a = ap.parse_args()
    for s, iid, k, text in search(a.query, a.kind, a.n):
        print(f'{k:7} {iid:42} {text}')
