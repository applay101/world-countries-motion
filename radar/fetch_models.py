"""3D model library: Kenney's CC0 3D kits (castles, pirate ships, trains, cars, city blocks, space, nature...).

Downloads each kit's zip from kenney.nl, stores it whole on the release "library-models" (one asset per kit, so the
release never hits GitHub's asset limit), lists every GLB model in library/models/index.json
  {"castle-kit/tower-square": {"kit": "castle-kit", "path": "<path of the .glb in the zip>", "zip_url": ...}}
and builds a numbered preview sheet per kit from the kit's own preview images (library/models/previews/<kit>.jpg).
Use in a script: {"type": "model", "models": [["castle-kit/tower-square", "Medieval tower", "tower"]]}.
"""
import io, json, os, re, subprocess, sys, time, urllib.request, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, 'library', 'models')
INDEX = os.path.join(LIB, 'index.json')
WORK = os.path.join(ROOT, 'build', 'models')
REPO = os.environ.get('GITHUB_REPOSITORY', 'applay101/world-countries-motion')
TAG = 'library-models'
UA = {'User-Agent': 'Mozilla/5.0 (world-countries-motion model library; github.com/applay101)'}
KITS = ['castle-kit', 'pirate-kit', 'car-kit', 'city-kit-commercial', 'city-kit-suburban', 'city-kit-roads', 'space-kit', 'train-kit',
        'nature-kit', 'fantasy-town-kit', 'holiday-kit', 'survival-kit', 'tower-defense-kit', 'graveyard-kit']


import http.cookiejar
_OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def fetch(url, referer=None):
    h = dict(UA)
    if referer: h['Referer'] = referer
    with _OPENER.open(urllib.request.Request(url, headers=h), timeout=120) as r:
        return r.read()


def zip_link(kit):
    """kenney.nl hands out a fresh signed link: /download-link/<hex of "assets/<kit>"> answers {"url": ...}."""
    page = f'https://kenney.nl/assets/{kit}'
    try:
        fetch(page)  # sets the session cookie the download endpoint expects
    except Exception as e:
        print(f'  page {kit}: {e}')
    did = f'assets/{kit}'.encode().hex()
    try:
        raw = fetch(f'https://kenney.nl/download-link/{did}', referer=page)
    except Exception as e:
        print(f'  download-link {kit}: {e}'); return None
    try:
        return json.loads(raw.decode()).get('url')
    except ValueError:
        print(f'  download-link {kit} answered: {raw[:160]!r}'); return None


def preview_sheet(kit, z, models):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return
    names = z.namelist(); cells = []
    for k, (key, path) in enumerate(models[:120]):
        stem = os.path.splitext(os.path.basename(path))[0]
        img = next((nm for nm in names if nm.lower().endswith('.png') and os.path.splitext(os.path.basename(nm))[0] == stem and 'preview' in nm.lower()), None)
        if img:
            cells.append((key.split('/', 1)[1], Image.open(io.BytesIO(z.read(img))).convert('RGBA')))
    if not cells:
        return
    cols, cell = 8, 200; rows = (len(cells) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * cell, rows * (cell + 26) + 50), (30, 36, 48)); d = ImageDraw.Draw(sheet)
    try: font = ImageFont.truetype('DejaVuSans-Bold.ttf', 15); big = ImageFont.truetype('DejaVuSans-Bold.ttf', 26)
    except OSError: font = big = ImageFont.load_default()
    d.text((12, 10), f'3D models: {kit}  ({len(models)})', fill=(255, 201, 74), font=big)
    for k, (name, im) in enumerate(cells):
        x, y = (k % cols) * cell, 50 + (k // cols) * (cell + 26); im.thumbnail((cell - 16, cell - 16))
        sheet.paste(im, (x + (cell - im.width) // 2, y + (cell - im.height) // 2), im); d.text((x + 6, y + cell), name[:24], fill=(255, 255, 255), font=font)
    os.makedirs(os.path.join(LIB, 'previews'), exist_ok=True); sheet.save(os.path.join(LIB, 'previews', kit + '.jpg'), quality=85)


def main():
    os.makedirs(WORK, exist_ok=True); os.makedirs(LIB, exist_ok=True)
    index = json.load(open(INDEX)) if os.path.exists(INDEX) else {}
    have = {e['kit'] for e in index.values()}
    uploads = []
    for kit in KITS:
        if kit in have:
            continue
        url = f'https://github.com/{REPO}/releases/download/{TAG}/kenney-{kit}.zip'
        fresh = False
        try:
            data = fetch(url)  # already stored on our release: just rebuild its index entries
        except Exception:
            try:
                link = zip_link(kit)
                if not link:
                    print('no zip link for', kit); continue
                data = fetch(link if link.startswith('http') else 'https://kenney.nl' + link, referer=f'https://kenney.nl/assets/{kit}')
                fresh = True; time.sleep(2)
            except Exception as e:
                print('skip', kit, e); continue
        z = zipfile.ZipFile(io.BytesIO(data))
        glbs = [nm for nm in z.namelist() if nm.lower().endswith('.glb')]
        if not glbs:
            print('no GLB models in', kit); continue
        if fresh:
            zp = os.path.join(WORK, f'kenney-{kit}.zip'); open(zp, 'wb').write(data); uploads.append(zp)
        models = []
        for nm in glbs:
            key = f'{kit}/' + os.path.splitext(os.path.basename(nm))[0]
            if key not in index:
                index[key] = {'kit': kit, 'path': nm, 'zip_url': url, 'license': 'CC0 (Kenney, kenney.nl)'}; models.append((key, nm))
        preview_sheet(kit, z, models)
        print(f'{kit}: {len(models)} models')
    if uploads:
        if subprocess.run(['gh', 'release', 'view', TAG, '-R', REPO], capture_output=True).returncode != 0:
            subprocess.run(['gh', 'release', 'create', TAG, '-R', REPO, '--title', 'Library: 3D models', '--notes', 'Kenney CC0 3D kits (kenney.nl). Index in library/models/index.json.'], check=True)
        subprocess.run(['gh', 'release', 'upload', TAG, '-R', REPO, '--clobber', *uploads], check=True)
    json.dump(dict(sorted(index.items())), open(INDEX, 'w'), indent=0)
    print('3D models:', len(index), 'in', len({e['kit'] for e in index.values()}), 'kits')


if __name__ == '__main__':
    main()
