"""Keep library/animated-emoji/index.json in sync with Google's Noto Animated Emoji (Lottie, CC BY 4.0).

Each entry: "<name>": {"cp": "<codepoint as in the Lottie URL>", "tags": [...], "cat": "<category>", "pop": <popularity>, "static": "<name>"}
Use in scripts as "anim:<name>" (pops, cards, era icons, markers). pipeline/prepare.py downloads only the animations a
script uses (https://fonts.gstatic.com/s/e/notoemoji/latest/<cp>/lottie.json), so nothing heavy is stored in git.
Credit: "Animated emoji: Google Noto Emoji, CC BY 4.0" (add to the description when an episode uses anim: icons).
"""
import json, os, re, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'library', 'animated-emoji', 'index.json')
API = 'https://googlefonts.github.io/noto-emoji-animation/data/api.json'


def main():
    req = urllib.request.Request(API, headers={'User-Agent': 'world-countries-motion library sync'})
    data = json.load(urllib.request.urlopen(req, timeout=60))
    old = json.load(open(OUT)) if os.path.exists(OUT) else {}
    idx = {}
    for ic in data.get('icons', []):
        tags = [t.strip(':') for t in ic.get('tags', []) if t.strip(':')]
        if not tags or not ic.get('codepoint'):
            continue
        name = re.sub(r'[^a-z0-9-]+', '-', tags[0].lower()).strip('-')
        if name in idx:
            continue
        idx[name] = {'cp': ic['codepoint'], 'tags': tags[1:], 'cat': (ic.get('categories') or [''])[0],
                     'pop': ic.get('popularity', 0), 'static': name}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(dict(sorted(idx.items())), open(OUT, 'w'), indent=0, ensure_ascii=False)
    new = sorted(set(idx) - set(old))
    print(f'animated emoji: {len(idx)} ({len(new)} new)' + (': ' + ', '.join(new[:20]) if new else ''))


if __name__ == '__main__':
    main()
