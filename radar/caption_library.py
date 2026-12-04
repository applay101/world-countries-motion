"""Describe every sticker and b-roll clip in words, with a free vision model, so assets can be found by search.

Writes library/catalog.json: {"lib:kings-024": {"kind": "sticker", "caption": "...", "tags": [...]},
                               "broll:pixabay-106139": {"kind": "broll", "caption": "...", "tags": [...]}}
Images are sent 10 at a time to the free_llm router (task "vision": Gemini first, then the other free vision models).
Each run does at most --max new items, so the free daily quota is never exhausted; the nightly job finishes the backlog.
Search the result with:  python3 pipeline/find_asset.py "red passport"

Usage: python3 radar/caption_library.py [--max 200] [--batch 10]
"""
import argparse, base64, io, json, os, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from free_llm import chat  # noqa: E402

CAT = os.path.join(ROOT, 'library', 'catalog.json')
STK = os.path.join(ROOT, 'library', 'stickers')
BROLL = os.path.join(ROOT, 'library', 'broll', 'index.json')

ASK = ("These are numbered images from the media library of a world geography and history YouTube channel. "
       "For EACH image give a precise caption of what it shows (max 12 words: object, colours, era or style, country if obvious) "
       "and 4-8 lowercase search tags (synonyms people would type), and a quality score 1-5 for use in a polished video "
       "(5 = sharp, well composed, beautiful; 3 = usable; 1 = blurry, ugly, watermark, burned-in text or logo, mostly empty) with short flags "
       "(stickers are small cut-out illustrations shown at 120-260 px: judge their design, not their resolution) "
       "like \"watermark\", \"text\", \"blurry\", \"dark\", \"logo\". Never guess names of real people. Return JSON: "
       '{"items": [{"k": 1, "caption": "...", "tags": ["...", "..."], "quality": 4, "flags": []}]}')


def jpeg_data_url(raw, max_side=384):
    from PIL import Image
    im = Image.open(io.BytesIO(raw))
    if im.mode in ('RGBA', 'LA', 'P'):
        im = im.convert('RGBA')
        bg = Image.new('RGB', im.size, (128, 128, 128)); bg.paste(im, mask=im.getchannel('A')); im = bg
    im = im.convert('RGB'); im.thumbnail((max_side, max_side))
    buf = io.BytesIO(); im.save(buf, 'JPEG', quality=82)
    return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()


def todo_items(cat):
    items = []
    redo = lambda iid: iid not in cat or cat[iid].get('quality') is None  # new, or captioned before quality scores existed
    for f in sorted(os.listdir(STK)):
        if f.endswith('.png') and redo('lib:' + f[:-4]):
            items.append(('lib:' + f[:-4], 'sticker', lambda f=f: open(os.path.join(STK, f), 'rb').read(), f[:-4].rsplit('-', 1)[0]))
    for e in (json.load(open(BROLL)) if os.path.exists(BROLL) else []):
        if redo('broll:' + e['id']):
            url = e['url'].replace('.mp4', '.jpg')
            items.append(('broll:' + e['id'], 'broll', lambda url=url: urllib.request.urlopen(url, timeout=60).read(), e.get('query', '')))
    items.sort(key=lambda it: it[0] in cat)  # brand-new items first, re-scores after
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--max', type=int, default=200)
    ap.add_argument('--batch', type=int, default=8)
    ap.add_argument('--minutes', type=float, default=25, help='stop after this much time (free quotas are slow)')
    a = ap.parse_args()
    cat = json.load(open(CAT)) if os.path.exists(CAT) else {}
    items = todo_items(cat)[:a.max]
    print(f'{len(items)} items to caption ({len(cat)} already done)')
    done, t0, fails = 0, time.time(), 0
    for s in range(0, len(items), a.batch):
        if time.time() - t0 > a.minutes * 60:
            print('time budget used, the rest continues tomorrow'); break
        chunk, parts = [], [{'type': 'text', 'text': ASK}]
        for iid, kind, load, hint in items[s:s + a.batch]:
            try:
                url = jpeg_data_url(load())
            except Exception as e:
                print('skip', iid, e); continue
            chunk.append((iid, kind, hint))
            parts += [{'type': 'text', 'text': f'#{len(chunk)} ({kind}, group: {hint})'}, {'type': 'image_url', 'image_url': {'url': url}}]
        if not chunk:
            continue
        try:
            r = chat(messages=[{'role': 'user', 'content': parts}], task='vision', want_json=True, max_tokens=2500, temperature=0.2, timeout=90, max_tries=4)
        except Exception as e:
            fails += 1
            print('batch failed:', str(e)[:300])
            if fails >= 2:
                print('two failed batches, stopping for today'); break
            continue
        got = {int(x.get('k', 0)): x for x in r['json'].get('items', []) if isinstance(x, dict)}
        for k, (iid, kind, hint) in enumerate(chunk, 1):
            x = got.get(k)
            if x and x.get('caption'):
                cat[iid] = {'kind': kind, 'caption': str(x['caption'])[:140],
                            'tags': [str(t).lower()[:30] for t in (x.get('tags') or [])][:10], 'by': r['provider'],
                            'quality': int(x['quality']) if str(x.get('quality', '')).isdigit() else None,
                            'flags': [str(f).lower()[:20] for f in (x.get('flags') or [])][:5]}
                done += 1
        json.dump(cat, open(CAT, 'w'), indent=0, ensure_ascii=False, sort_keys=True)
        print(f"batch {s // a.batch + 1}: {len(got)} captions by {r['provider']}/{r['model']}")
        time.sleep(8)  # stay under the free per-minute limits
    print(f'captioned {done} new items; catalog has {len(cat)}')


if __name__ == '__main__':
    main()
