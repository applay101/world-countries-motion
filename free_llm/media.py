"""Free IMAGE and VIDEO generation, same idea as the text router: try free providers in order.

Images:  Cloudflare Workers AI FLUX.1 schnell (CF_API_TOKEN + CF_ACCOUNT_ID, ~150 images/day free)
         -> Zhipu CogView-3-Flash (ZAI_API_KEY, free model)
         -> Pollinations (no key: 768 px max, small logo, one image per ~45 s; POLLINATIONS_API_KEY removes both)
Videos:  Zhipu CogVideoX-Flash (ZAI_API_KEY, free model, text-to-video or image-to-video)
         -> Pollinations video (POLLINATIONS_API_KEY with free pollen; model seedance)

Request: free_llm/media-requests/<name>.json
  {"jobs": [{"id": "hero", "type": "image", "prompt": "...", "width": 1280, "height": 720},
            {"id": "clip", "type": "video", "prompt": "...", "image_url": "optional first frame"}]}
Result:  files go to the GitHub release "free-media" (public URLs), list in free_llm/media-results/<name>.json + .md
Run by .github/workflows/free-media.yml. Free media is fine for drafts, b-roll and backgrounds;
the main story shots stay on KIE (MiniMax), which is far better.
"""
import base64, json, os, subprocess, sys, time, urllib.parse, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'media-out')
UA = 'world-countries-motion-free-media/1.0'
ZHIPU = 'https://open.bigmodel.cn/api/paas/v4'


def env(k):
    return os.environ.get(k, '').strip()


def http(url, data=None, headers=None, timeout=180, raw=False):
    h = {'User-Agent': UA, **(headers or {})}
    if data is not None and not isinstance(data, bytes):
        data = json.dumps(data).encode()
        h.setdefault('Content-Type', 'application/json')
    req = urllib.request.Request(url, data=data, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'HTTP {e.code}: {e.read().decode("utf-8", "replace")[:300]}')
    return body if raw else json.loads(body.decode('utf-8', 'replace'))


def save(name, data):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name)
    with open(p, 'wb') as f:
        f.write(data)
    return p


# ---------- images ----------
def img_cloudflare(job, fname):
    if not (env('CF_API_TOKEN') and env('CF_ACCOUNT_ID')):
        return None
    url = f"https://api.cloudflare.com/client/v4/accounts/{env('CF_ACCOUNT_ID')}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    r = http(url, {'prompt': job['prompt'][:2048], 'steps': job.get('steps', 8)},
             {'Authorization': 'Bearer ' + env('CF_API_TOKEN')})
    b64 = (r.get('result') or {}).get('image')
    if not b64:
        raise RuntimeError('no image: ' + json.dumps(r)[:200])
    return save(fname + '.jpg', base64.b64decode(b64))


def img_zhipu(job, fname):
    if not env('ZAI_API_KEY'):
        return None
    w, h = job.get('width', 1024), job.get('height', 1024)
    size = '1440x720' if w > h else ('720x1440' if h > w else '1024x1024')
    r = http(ZHIPU + '/images/generations', {'model': 'cogview-3-flash', 'prompt': job['prompt'], 'size': size},
             {'Authorization': 'Bearer ' + env('ZAI_API_KEY')})
    u = ((r.get('data') or [{}])[0]).get('url')
    if not u:
        raise RuntimeError('no image: ' + json.dumps(r)[:200])
    return save(fname + '.png', http(u, raw=True))


def img_pollinations(job, fname):
    q = {'width': job.get('width', 1024), 'height': job.get('height', 1024), 'seed': job.get('seed', int(time.time()) % 99999)}
    headers = {}
    if env('POLLINATIONS_API_KEY'):
        url = 'https://gen.pollinations.ai/image/' + urllib.parse.quote(job['prompt'])
        q.update({'model': job.get('model', 'flux'), 'nologo': 'true'})
        headers['Authorization'] = 'Bearer ' + env('POLLINATIONS_API_KEY')
    else:
        url = 'https://image.pollinations.ai/prompt/' + urllib.parse.quote(job['prompt'])
    data = http(url + '?' + urllib.parse.urlencode(q), headers=headers, raw=True, timeout=240)
    if len(data) < 5000:
        raise RuntimeError('tiny response: ' + data[:200].decode('utf-8', 'replace'))
    return save(fname + '.jpg', data)


# ---------- videos ----------
def vid_zhipu(job, fname):
    if not env('ZAI_API_KEY'):
        return None
    auth = {'Authorization': 'Bearer ' + env('ZAI_API_KEY')}
    body = {'model': 'cogvideox-flash', 'prompt': job['prompt']}
    if job.get('image_url'):
        body['image_url'] = job['image_url']
    r = http(ZHIPU + '/videos/generations', body, auth)
    tid = r.get('id')
    if not tid:
        raise RuntimeError('no task id: ' + json.dumps(r)[:200])
    for _ in range(90):                       # up to ~15 minutes
        time.sleep(10)
        s = http(f'{ZHIPU}/async-result/{tid}', headers=auth)
        st = s.get('task_status')
        if st == 'SUCCESS':
            u = (s.get('video_result') or [{}])[0].get('url')
            return save(fname + '.mp4', http(u, raw=True, timeout=300))
        if st == 'FAIL':
            raise RuntimeError('task failed: ' + json.dumps(s)[:200])
    raise RuntimeError('timed out')


def vid_pollinations(job, fname):
    if not env('POLLINATIONS_API_KEY'):
        return None
    q = {'model': job.get('model', 'seedance'), 'duration': job.get('duration', 5),
         'aspectRatio': job.get('aspect', '16:9')}
    if job.get('image_url'):
        q['image'] = job['image_url']
    url = 'https://gen.pollinations.ai/image/' + urllib.parse.quote(job['prompt']) + '?' + urllib.parse.urlencode(q)
    data = http(url, headers={'Authorization': 'Bearer ' + env('POLLINATIONS_API_KEY')}, raw=True, timeout=600)
    if len(data) < 20000:
        raise RuntimeError('tiny response: ' + data[:200].decode('utf-8', 'replace'))
    return save(fname + '.mp4', data)


CHAINS = {
    'image': [('cloudflare', img_cloudflare), ('zhipu', img_zhipu), ('pollinations', img_pollinations)],
    'video': [('zhipu', vid_zhipu), ('pollinations', vid_pollinations)],
}


def generate(job, fname):
    tried = []
    chain = CHAINS[job.get('type', 'image')]
    if job.get('only'):
        chain = [c for c in chain if c[0] in job['only']]
    for name, fn in chain:
        try:
            p = fn(job, fname)
            if p is None:
                tried.append({'provider': name, 'error': 'no key'})
                continue
            return {'ok': True, 'provider': name, 'file': os.path.basename(p), 'tried': tried}
        except Exception as e:
            tried.append({'provider': name, 'error': str(e)[:200]})
            print(f'[free_media] {name} failed: {str(e)[:160]}', file=sys.stderr)
    return {'ok': False, 'error': 'no free provider produced it', 'tried': tried}


def upload(paths):
    """Attach files to the public release 'free-media'; returns their download URLs."""
    repo = env('GITHUB_REPOSITORY')
    if not (repo and env('GH_TOKEN') and paths):
        return {}
    if subprocess.run(['gh', 'release', 'view', 'free-media'], capture_output=True).returncode != 0:
        subprocess.run(['gh', 'release', 'create', 'free-media', '--title', 'Free media (images & videos)',
                        '--notes', 'Made with free image/video APIs by free_llm/media.py'], check=True)
    subprocess.run(['gh', 'release', 'upload', 'free-media', '--clobber', *paths], check=True)
    return {os.path.basename(p): f'https://github.com/{repo}/releases/download/free-media/{os.path.basename(p)}' for p in paths}


def run(path):
    with open(path, encoding='utf-8') as f:
        req = json.load(f)
    name = os.path.splitext(os.path.basename(path))[0]
    results = []
    for i, job in enumerate(req.get('jobs', [])):
        jid = job.get('id') or f'job{i + 1}'
        r = generate(job, f'{name}-{jid}')
        results.append({'id': jid, 'type': job.get('type', 'image'), 'prompt': job['prompt'], **r})
    files = [os.path.join(OUT, r['file']) for r in results if r['ok']]
    urls = upload(files)
    for r in results:
        if r['ok']:
            r['url'] = urls.get(r['file'], '')
    os.makedirs(os.path.join(HERE, 'media-results'), exist_ok=True)
    base = os.path.join(HERE, 'media-results', name)
    with open(base + '.json', 'w', encoding='utf-8') as f:
        json.dump({'request': name, 'results': results}, f, ensure_ascii=False, indent=1)
    md = [f'# {name}', '']
    for r in results:
        if r['ok']:
            md += [f"## {r['id']} ({r['type']}, {r['provider']})", '', (f"![{r['id']}]({r['url']})" if r['type'] == 'image' else r['url']), '']
        else:
            md += [f"## {r['id']} ❌", '', json.dumps(r['tried'], ensure_ascii=False), '']
    with open(base + '.md', 'w', encoding='utf-8') as f:
        f.write('\n'.join(md))
    print(f"{name}: {sum(r['ok'] for r in results)}/{len(results)} made")


if __name__ == '__main__':
    for p in sys.argv[1:]:
        run(p)
