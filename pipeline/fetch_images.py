"""Public-domain and openly licensed pictures (paintings, old maps, historical photos, artefacts) for the library,
turned into 1920x1080 Ken Burns clips that any `footage` scene can use like b-roll.

Sources (no keys): Wikimedia Commons first, Art Institute of Chicago (CC0 public-domain works); The Met's API is kept but unused (410 Gone),
Wikimedia Commons (only public domain, CC0 and CC BY; never NC/ND/SA). Each picture becomes a clip id like
"met-436535", "aic-27992" or "wm-<hash>" in library/broll/index.json (with title, author, licence and page for credits),
stored on the "library-broll" release next to the b-roll footage, with a numbered contact sheet in library/broll/previews/.

Usage:
  python3 pipeline/fetch_images.py "Ottoman Empire map" "Silk Road painting" --count 4
  python3 pipeline/fetch_images.py --file library/images/requests.txt          # "query | count" per line
"""
import argparse, datetime, hashlib, json, os, re, subprocess, sys, time, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'pipeline'))
import fetch_broll as FB  # noqa: E402  (index, contact sheets, release upload)

UA = {'User-Agent': 'world-countries-motion image library (github.com/applay101/world-countries-motion)', 'AIC-User-Agent': 'world-countries-motion (github.com/applay101)'}
CLIP_LEN = 7.0


def get_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def met(q, n):
    d = get_json('https://collectionapi.metmuseum.org/public/collection/v1/search?' + urllib.parse.urlencode({'hasImages': 'true', 'q': q}))
    out = []
    for oid in (d.get('objectIDs') or [])[:n * 6]:
        try:
            o = get_json(f'https://collectionapi.metmuseum.org/public/collection/v1/objects/{oid}')
        except Exception:
            continue
        if not o.get('isPublicDomain') or not o.get('primaryImage'):
            continue
        out.append({'source': 'met', 'source_id': str(oid), 'img': o['primaryImage'], 'title': o.get('title', ''),
                    'author': o.get('artistDisplayName') or 'The Metropolitan Museum of Art', 'date': o.get('objectDate', ''),
                    'page_url': o.get('objectURL'), 'license': 'CC0 (The Met Open Access, https://www.metmuseum.org/policies/image-resources)'})
        if len(out) >= n:
            break
        time.sleep(0.3)
    return out


def aic(q, n):
    url = 'https://api.artic.edu/api/v1/artworks/search?' + urllib.parse.urlencode(
        {'q': q, 'query[term][is_public_domain]': 'true', 'fields': 'id,title,image_id,artist_display,date_display', 'limit': n * 2})
    out = []
    for a in get_json(url).get('data', []):
        if not a.get('image_id'):
            continue
        out.append({'source': 'aic', 'source_id': str(a['id']), 'img': f"https://www.artic.edu/iiif/2/{a['image_id']}/full/843,/0/default.jpg",
                    'title': a.get('title', ''), 'author': (a.get('artist_display') or 'Art Institute of Chicago').split('\n')[0],
                    'date': a.get('date_display', ''), 'page_url': f"https://www.artic.edu/artworks/{a['id']}",
                    'license': 'CC0 (Art Institute of Chicago public domain, https://www.artic.edu/open-access)'})
        if len(out) >= n:
            break
    return out


OK_LIC = re.compile(r'^(public domain|pd|cc0|cc by( \d(\.\d)?)?)$', re.I)


def wikimedia(q, n):
    url = 'https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode({
        'action': 'query', 'format': 'json', 'generator': 'search', 'gsrsearch': q + ' filetype:bitmap', 'gsrnamespace': 6,
        'gsrlimit': n * 5, 'prop': 'imageinfo', 'iiprop': 'url|extmetadata|size', 'iiurlwidth': 2000})
    out = []
    for p in (get_json(url).get('query') or {}).get('pages', {}).values():
        ii = (p.get('imageinfo') or [{}])[0]; md = ii.get('extmetadata') or {}
        lic = re.sub(r'<[^>]+>', '', (md.get('LicenseShortName') or {}).get('value', '')).strip()
        if not OK_LIC.match(lic) or ii.get('width', 0) < 900:
            continue
        if re.search(r'every year|youtube|screenshot|thumbnail|meme', p['title'], re.I):
            continue  # frames of other people's videos, even when tagged CC0, never enter the library
        artist = re.sub(r'<[^>]+>', '', (md.get('Artist') or {}).get('value', '')).strip()[:80] or 'Wikimedia Commons'
        out.append({'source': 'wikimedia', 'source_id': hashlib.sha1(p['title'].encode()).hexdigest()[:10], 'img': ii.get('thumburl') or ii.get('url'),
                    'title': p['title'].replace('File:', ''), 'author': artist, 'date': re.sub(r'<[^>]+>', '', (md.get('DateTimeOriginal') or {}).get('value', ''))[:30],
                    'page_url': ii.get('descriptionurl'), 'license': f'{lic} (Wikimedia Commons)'})
        if len(out) >= n:
            break
    return out


def kenburns(img_path, out, poster, k):
    """Picture -> 7 s 1920x1080 clip: blurred fill behind, the whole picture visible, a slow push-in that alternates direction."""
    z = '1+0.06*on/210' if k % 2 == 0 else '1.06-0.06*on/210'
    vf = ('[0:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,boxblur=30:3,eq=brightness=-0.08[bg];'
          '[0:v]scale=1920:1080:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,'
          f"scale=3840:2160,zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=210:s=1920x1080:fps=30,format=yuv420p")
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-loop', '1', '-i', img_path, '-filter_complex', vf, '-t', str(CLIP_LEN),
                    '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-movflags', '+faststart', out], check=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', '1', '-i', out, '-frames:v', '1', '-vf', 'scale=480:270', poster], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('queries', nargs='*'); ap.add_argument('--file'); ap.add_argument('--count', type=int, default=4)
    ap.add_argument('--no-upload', action='store_true')
    a = ap.parse_args()
    jobs = [(q, a.count) for q in a.queries]
    if a.file and os.path.exists(a.file):
        for line in open(a.file, encoding='utf-8'):
            line = line.split('#', 1)[0].strip()
            if line:
                q, _, n = line.partition('|'); jobs.append((q.strip(), int(n) if n.strip().isdigit() else a.count))
    os.makedirs(FB.WORK, exist_ok=True)
    index = json.load(open(FB.INDEX)) if os.path.exists(FB.INDEX) else []
    have = {e['id'] for e in index}
    new_files, today = [], datetime.date.today().isoformat()
    for query, n in jobs:
        n = max(1, min(n, 8)); qkey = 'pic: ' + query
        if sum(1 for e in index if e['query'] == qkey) >= n:
            print('skip (already in library):', query); continue
        cands = []
        for fn in (wikimedia, aic):  # The Met's search API answers 410 Gone since late 2026
            try:
                cands += fn(query, n)
            except Exception as e:
                print('WARNING', fn.__name__, query, e)
        groups = [[c for c in cands if c['source'] == s] for s in ('met', 'aic', 'wikimedia')]
        mixed = [g[k] for k in range(max(map(len, groups), default=0)) for g in groups if k < len(g)]
        added = []
        for k, c in enumerate(mixed):
            if len(added) >= n:
                break
            cid = {'met': 'met', 'aic': 'aic', 'wikimedia': 'wm'}[c['source']] + '-' + c['source_id']
            if cid in have:
                continue
            raw, out, poster = (os.path.join(FB.WORK, cid + x) for x in ('.src.jpg', '.mp4', '.jpg'))
            try:
                req = urllib.request.Request(c['img'], headers=UA)
                with urllib.request.urlopen(req, timeout=120) as r, open(raw, 'wb') as f: f.write(r.read())
                kenburns(raw, out, poster, k); os.remove(raw)
            except Exception as e:
                print('WARNING failed', cid, e); continue
            e = {'id': cid, 'query': qkey, 'source': c['source'], 'source_id': c['source_id'], 'duration': CLIP_LEN, 'width': 1920, 'height': 1080,
                 'file': cid + '.mp4', 'url': f'https://github.com/{FB.REPO}/releases/download/{FB.TAG}/{cid}.mp4', 'poster': cid + '.jpg',
                 'page_url': c['page_url'], 'author': c['author'], 'author_url': c['page_url'], 'tags': [c['title'][:80], c.get('date', '')],
                 'license': c['license'], 'kind': 'picture', 'added': today}
            index.append(e); have.add(cid); added.append(e); new_files += [out, poster]
            print('added', cid, '-', c['title'][:60], '|', c['license'][:30])
        if added:
            sheet = FB.contact_sheet([x for x in index if x['query'] == qkey], qkey, FB.WORK)
            if sheet: print('preview', sheet)
        else:
            print('nothing new for', query)
    if new_files and not a.no_upload:
        FB.upload(new_files)
    index.sort(key=lambda e: (e['query'], e['id']))
    json.dump(index, open(FB.INDEX, 'w'), indent=1, ensure_ascii=False)
    print('library now has %d clips' % len(index))


if __name__ == '__main__':
    main()
