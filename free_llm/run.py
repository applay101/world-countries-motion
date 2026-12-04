"""Run a batch of prompts on the free LLMs, from a request file.

Request: free_llm/requests/<name>.json
  {"task": "write", "system": "optional shared system prompt", "commercial_only": false,
   "jobs": [{"id": "hooks", "prompt": "...", "json": false, "max_tokens": 1500, "task": "fast"}, ...]}
  (or a single {"prompt": "..."} instead of "jobs")
Result:  free_llm/results/<name>.json (+ <name>.md to read on the phone)

Run by .github/workflows/free-llm-run.yml on every push of a request file, or by hand:
  python3 free_llm/run.py free_llm/requests/<name>.json
"""
import json, os, sys, time
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from free_llm.router import chat, HERE  # noqa: E402


def run(path):
    with open(path, encoding='utf-8') as f:
        req = json.load(f)
    name = os.path.splitext(os.path.basename(path))[0]
    jobs = req.get('jobs') or [{'id': 'main', **{k: v for k, v in req.items() if k in ('prompt', 'messages', 'json', 'max_tokens')}}]
    out = {'request': name, 'started': datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC'), 'results': []}
    for i, j in enumerate(jobs):
        jid = j.get('id') or f'job{i + 1}'
        try:
            r = chat(j.get('prompt'), messages=j.get('messages'), system=j.get('system', req.get('system')),
                     task=j.get('task', req.get('task', 'write')), max_tokens=j.get('max_tokens', req.get('max_tokens', 2048)),
                     temperature=j.get('temperature', req.get('temperature', 0.7)), want_json=j.get('json', False),
                     only=j.get('only', req.get('only')), commercial_only=req.get('commercial_only', False))
            out['results'].append({'id': jid, 'ok': True, **r})
        except Exception as e:
            out['results'].append({'id': jid, 'ok': False, 'error': str(e)[:2000]})
        time.sleep(1)
    out['finished'] = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    os.makedirs(os.path.join(HERE, 'results'), exist_ok=True)
    base = os.path.join(HERE, 'results', name)
    with open(base + '.json', 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    md = [f'# {name}', '']
    for r in out['results']:
        md.append(f"## {r['id']}  ({r.get('provider', '—')} / {r.get('model', '—')})" if r['ok'] else f"## {r['id']}  ❌")
        md += ['', r['text'] if r['ok'] else r['error'], '']
    with open(base + '.md', 'w', encoding='utf-8') as f:
        f.write('\n'.join(md))
    ok = sum(r['ok'] for r in out['results'])
    print(f'{name}: {ok}/{len(out["results"])} jobs answered')
    return ok


if __name__ == '__main__':
    paths = sys.argv[1:]
    if not paths:
        sys.exit('usage: run.py free_llm/requests/<name>.json ...')
    for p in paths:
        run(p)
