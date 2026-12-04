"""Pre-fetch real footage for the NEXT ideas in ideas.md, so the library already has it when an episode is written.

For the first unchecked ideas not handled yet, a free LLM (free_llm router) suggests 2-3 short stock-footage
searches per idea (filmable places, landscapes, landmarks, space shots). They are fetched with
pipeline/fetch_broll.py (Pixabay / Pexels / NASA) at a few clips each. Handled ideas are remembered in
library/broll/prefetch.json, so each idea is done once and the library only grows as fast as the queue.

Usage: python3 radar/broll_prefetch.py [--ideas 2] [--clips 3] [--dry]
"""
import argparse, hashlib, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from free_llm import chat  # noqa: E402

LOG = os.path.join(ROOT, 'library', 'broll', 'prefetch.json')
INDEX = os.path.join(ROOT, 'library', 'broll', 'index.json')

PROMPT = """You plan stock-footage (b-roll) searches for a world geography / history YouTube channel.
For each video idea below, give 2 or 3 search queries for REAL filmed footage on Pixabay/Pexels/NASA that would look great
between animated maps. Rules: 2-4 words each, concrete and filmable (a city skyline, a landscape, a landmark, a market,
a coastline, Earth from space), English, no people's names, no logos, no flags, no text, no news events, no war footage.
Prefer iconic places of the countries the idea is about.
For history, culture, flags or empire ideas ALSO give 1-2 "pictures" searches for public-domain museum pictures
(e.g. "Ottoman miniature painting", "antique world map", "Roman mosaic"); give [] for other ideas. Return JSON:
{"ideas": [{"n": 1, "queries": ["...", "..."], "pictures": ["..."]}]}

Ideas:
"""


def unchecked_ideas():
    out = []
    for line in open(os.path.join(ROOT, 'ideas.md'), encoding='utf-8'):
        if line.startswith('- [ ]'):
            out.append(line[5:].strip())
    return out


def key(idea):
    return hashlib.sha1(idea[:160].encode()).hexdigest()[:12]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ideas', type=int, default=2)
    ap.add_argument('--clips', type=int, default=3)
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    log = json.load(open(LOG)) if os.path.exists(LOG) else {}
    todo = [i for i in unchecked_ideas() if key(i) not in log][:a.ideas]
    if not todo:
        print('prefetch: every queued idea already has footage'); return
    have_q = {e['query'].lower() for e in (json.load(open(INDEX)) if os.path.exists(INDEX) else [])}
    text = '\n'.join(f'{k + 1}. {re.sub(r"[(][^)]*[)]", "", i)[:400]}' for k, i in enumerate(todo))
    r = chat(PROMPT + text, task='write', want_json=True, max_tokens=1500, temperature=0.4)
    plan, pics = {}, {}
    for k, x in enumerate(r['json'].get('ideas', [])):
        n = int(x.get('n', k + 1))
        plan[n] = [q.strip() for q in x.get('queries', []) if isinstance(q, str) and q.strip()]
        pics[n] = [q.strip() for q in x.get('pictures', []) if isinstance(q, str) and q.strip()][:2]
    queries, pictures = [], []
    for k, idea in enumerate(todo):
        pictures += pics.get(k + 1, [])
        qs = [q for q in plan.get(k + 1, [])[:3] if q.lower() not in have_q and 2 <= len(q.split()) <= 5]
        log[key(idea)] = {'idea': idea[:120], 'queries': qs, 'pictures': pics.get(k + 1, []), 'by': f"{r['provider']}/{r['model']}"}
        queries += qs
        print(f'idea {k + 1}: {idea[:70]}... -> {qs}')
    if queries and not a.dry:
        subprocess.run([sys.executable, os.path.join(ROOT, 'pipeline', 'fetch_broll.py'), *queries, '--count', str(a.clips)], check=False)
    if pictures and not a.dry:
        print('pictures:', pictures)
        subprocess.run([sys.executable, os.path.join(ROOT, 'pipeline', 'fetch_images.py'), *pictures, '--count', '3'], check=False)
    if not a.dry:
        json.dump(log, open(LOG, 'w'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main()
