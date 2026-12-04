"""Tool radar: new releases of the tools and libraries the channel is built on (Remotion, Lottie, Whisper, TTS, free
model lists, open video models...). Compares with radar/state.json and writes radar/tools.json for the weekly report.
Uses the GitHub API (GITHUB_TOKEN in Actions for a higher rate limit). npm packages themselves are kept up to date by
Dependabot (.github/dependabot.yml), which opens a pull request for each update.
"""
import json, os, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, 'radar', 'state.json')
OUT = os.path.join(ROOT, 'radar', 'tools.json')
REPOS = {
    'remotion-dev/remotion': 'Remotion (the video engine)',
    'airbnb/lottie-web': 'Lottie (animated icons)',
    'googlefonts/noto-emoji-animation': 'Noto animated emoji',
    'greensock/GSAP': 'GSAP (animation)',
    'mrdoob/three.js': 'Three.js (3D)',
    'SYSTRAN/faster-whisper': 'faster-whisper (subtitles)',
    'm-bain/whisperX': 'WhisperX (word-timed subtitles)',
    'WyattBlue/auto-editor': 'auto-editor (silence trimming)',
    'thewh1teagle/kokoro-onnx': 'Kokoro TTS (narration)',
    'danielgatis/rembg': 'rembg (sticker cut-out)',
    'Lightricks/LTX-Video': 'LTX-Video (open video model)',
    'Wan-Video/Wan2.2': 'Wan (open video model)',
    'black-forest-labs/flux': 'FLUX (open image model)',
    'pollinations/pollinations': 'Pollinations (free image/video API)',
    'mnfst/awesome-free-llm-apis': 'Awesome Free LLM APIs (free model list)',
}


def gh(path):
    h = {'User-Agent': 'radar', 'Accept': 'application/vnd.github+json'}
    if os.environ.get('GITHUB_TOKEN'):
        h['Authorization'] = 'Bearer ' + os.environ['GITHUB_TOKEN']
    with urllib.request.urlopen(urllib.request.Request('https://api.github.com/' + path, headers=h), timeout=30) as r:
        return json.load(r)


def latest(repo):
    try:
        r = gh(f'repos/{repo}/releases/latest')
        return r.get('tag_name'), r.get('published_at', '')[:10], r.get('html_url')
    except Exception:
        pass
    try:  # no releases: use the last commit date
        c = gh(f'repos/{repo}/commits?per_page=1')[0]
        return c['sha'][:7], c['commit']['committer']['date'][:10], c['html_url']
    except Exception as e:
        return None, None, str(e)[:80]


def main():
    state = json.load(open(STATE)) if os.path.exists(STATE) else {}
    seen = state.setdefault('tools', {})
    rows = []
    for repo, label in REPOS.items():
        tag, date, url = latest(repo)
        if not tag:
            continue
        new = seen.get(repo) not in (None, tag)
        rows.append({'repo': repo, 'label': label, 'version': tag, 'date': date, 'url': url, 'new': new, 'first_seen': repo not in seen})
        seen[repo] = tag
    json.dump(state, open(STATE, 'w'), indent=1, ensure_ascii=False)
    json.dump(rows, open(OUT, 'w'), indent=1, ensure_ascii=False)
    print('tools:', sum(r['new'] for r in rows), 'new releases of', len(rows))


if __name__ == '__main__':
    main()
