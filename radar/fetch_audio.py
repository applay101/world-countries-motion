"""Sound library: real sound effects and music beds with licences that allow commercial use and editing.

Source: Openverse (api.openverse.org, no key; it indexes Freesound, Jamendo, Wikimedia and others) with
license_type=commercial,modification, so NC and ND licences never enter. CC0 is preferred; CC BY is kept with its
credit line. Files are normalised with ffmpeg (SFX trimmed to <= 4 s, music beds <= 4 min, both 48 kHz stereo MP3),
stored on the release "library-audio", and listed in library/audio/index.json:
  {"id": "sfx-whoosh-01", "kind": "sfx" | "music", "role": "whoosh" | ..., "mood": "epic" | ..., "title", "creator",
   "license", "license_url", "page_url", "source", "duration", "url", "credit"}
Use: script "music": "lib:<id>" or "lib:mood:<mood>", and "sfx": "real" (pipeline/mix.py). Run nightly by library-grow.yml;
each run adds a few items per role/mood until the targets are met.
"""
import json, os, re, subprocess, sys, time, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, 'library', 'audio')
INDEX = os.path.join(LIB, 'index.json')
WORK = os.path.join(ROOT, 'build', 'audio')
REPO = os.environ.get('GITHUB_REPOSITORY', 'applay101/world-countries-motion')
TAG = 'library-audio'
UA = {'User-Agent': 'world-countries-motion audio library (github.com/applay101/world-countries-motion)'}

SFX = {  # role: (search, target count)
    'whoosh': ('whoosh transition', 6), 'swish': ('swoosh fast', 5), 'impact': ('cinematic impact hit', 5), 'boom': ('cinematic boom low', 4),
    'hit': ('punch hit short', 4), 'pop': ('pop bubble ui', 5), 'tick': ('clock tick', 3), 'ding': ('bell ding notification', 3),
    'sparkle': ('magic sparkle chime', 4), 'riser': ('riser tension build', 4), 'paper': ('paper map unfold', 3), 'typewriter': ('typewriter keys', 2),
    'crowd': ('crowd ambience market', 3), 'ocean': ('ocean waves ambience', 3), 'wind': ('wind ambience', 2), 'city': ('city street ambience traffic', 3),
    'battle': ('sword clash', 3), 'horse': ('horse gallop', 2), 'cannon': ('cannon shot', 2), 'camera': ('camera shutter', 2),
}
MUSIC = {  # mood: (search, target count)
    'epic': ('epic cinematic orchestral', 5), 'documentary': ('documentary background ambient', 5), 'upbeat': ('upbeat travel happy', 5),
    'tension': ('suspense mystery dark', 4), 'world': ('world music ethnic', 4), 'middle-east': ('middle eastern oud', 3),
    'asia': ('asian traditional instrumental', 3), 'latin': ('latin guitar instrumental', 3), 'medieval': ('medieval celtic instrumental', 3),
    'lofi': ('lofi chill instrumental', 3),
}


def get_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def search(q, category, length, n):
    # Openverse's category/length filters return nothing for most Freesound audio, so search plainly and filter by duration here
    params = {'q': q + (' music' if category == 'music' and 'music' not in q else ''), 'license_type': 'commercial,modification',
              'page_size': 20, 'mature': 'false'}
    return get_json('https://api.openverse.org/v1/audio/?' + urllib.parse.urlencode(params)).get('results', [])


def credit(r):
    lic = (r.get('license') or '').upper()
    ver = r.get('license_version') or ''
    if lic in ('CC0', 'PDM'):
        return f"\"{r.get('title')}\" by {r.get('creator') or 'unknown'} ({'CC0' if lic == 'CC0' else 'Public Domain'})"
    return f"\"{r.get('title')}\" by {r.get('creator') or 'unknown'}, licensed CC {lic} {ver} ({r.get('foreign_landing_url')})"


def prepare(src, dst, kind):
    if kind == 'sfx':
        af = 'silenceremove=start_periods=1:start_threshold=-50dB,atrim=0:4,afade=t=out:st=3.6:d=0.4,loudnorm=I=-16:TP=-1.5'
    else:
        af = 'atrim=0:240,afade=t=in:d=1,afade=t=out:st=236:d=4,loudnorm=I=-18:TP=-1.5'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-vn', '-af', af, '-ar', '48000', '-ac', '2', '-b:a', '192k', dst], check=True)
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', dst], capture_output=True, text=True).stdout.strip()
    return round(float(out or 0), 2)


def upload(paths):
    if not paths: return
    if subprocess.run(['gh', 'release', 'view', TAG, '-R', REPO], capture_output=True).returncode != 0:
        subprocess.run(['gh', 'release', 'create', TAG, '-R', REPO, '--title', 'Library: sound effects and music',
                        '--notes', 'CC0 / CC BY audio from Openverse (Freesound, Jamendo, Wikimedia). Credits in library/audio/index.json.'], check=True)
    for k in range(0, len(paths), 10):
        subprocess.run(['gh', 'release', 'upload', TAG, '-R', REPO, '--clobber', *paths[k:k + 10]], check=True)


def main(per_run=2):
    os.makedirs(WORK, exist_ok=True); os.makedirs(LIB, exist_ok=True)
    index = json.load(open(INDEX)) if os.path.exists(INDEX) else []
    seen = {e['source_id'] for e in index}
    files = []
    plan = [('sfx', role, q, n, 'short') for role, (q, n) in SFX.items()] + [('music', mood, q, n, None) for mood, (q, n) in MUSIC.items()]
    for kind, key, q, target, length in plan:
        have = [e for e in index if e['kind'] == kind and e.get('role' if kind == 'sfx' else 'mood') == key]
        if len(have) >= target:
            continue
        try:
            res = search(q, 'sound_effect' if kind == 'sfx' else 'music', length, target)
            if not res: print('no results for', q)
        except Exception as e:
            print('search failed', q, e); time.sleep(5); continue
        res.sort(key=lambda r: (r.get('license') not in ('cc0', 'pdm'), -(r.get('duration') or 0) if kind == 'music' else (r.get('duration') or 99999)))
        added = 0
        for r in res:
            if added >= per_run or len(have) + added >= target: break
            if r['id'] in seen or not r.get('url'): continue
            dur = (r.get('duration') or 0) / 1000
            if kind == 'music' and dur and dur < 60: continue
            if kind == 'sfx' and (not dur or dur > (60 if key in ('crowd', 'ocean', 'wind', 'city') else 12)): continue
            iid = f"{kind}-{key}-{len(have) + added + 1:02d}"
            src = os.path.join(WORK, iid + '.src'); dst = os.path.join(WORK, iid + '.mp3')
            try:
                req = urllib.request.Request(r['url'], headers=UA)
                with urllib.request.urlopen(req, timeout=120) as resp, open(src, 'wb') as f: f.write(resp.read())
                d = prepare(src, dst, kind); os.remove(src)
            except Exception as e:
                print('skip', r.get('title'), e); continue
            if d < (0.15 if kind == 'sfx' else 45): continue
            e = {'id': iid, 'kind': kind, ('role' if kind == 'sfx' else 'mood'): key, 'title': r.get('title'), 'creator': r.get('creator'),
                 'license': f"CC {r.get('license', '').upper()} {r.get('license_version') or ''}".strip(), 'license_url': r.get('license_url'),
                 'page_url': r.get('foreign_landing_url'), 'source': r.get('source') or r.get('provider'), 'source_id': r['id'], 'duration': d,
                 'file': iid + '.mp3', 'url': f'https://github.com/{REPO}/releases/download/{TAG}/{iid}.mp3', 'credit': credit(r),
                 'tags': (r.get('tags') and [t.get('name') for t in r['tags'][:8]]) or []}
            index.append(e); seen.add(r['id']); files.append(dst); added += 1
            print('added', iid, '-', (r.get('title') or '')[:50], '|', e['license'])
        time.sleep(1.5)
    upload(files)
    index.sort(key=lambda e: e['id'])
    json.dump(index, open(INDEX, 'w'), indent=1, ensure_ascii=False)
    print('audio library:', sum(e['kind'] == 'sfx' for e in index), 'sfx,', sum(e['kind'] == 'music' for e in index), 'music beds')


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2)
