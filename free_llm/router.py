"""Free LLM router: one call, many free providers, automatic fallback.

    from free_llm import chat
    r = chat("Write 5 hooks about Japan", task="write")
    print(r["text"], r["provider"], r["model"])

Tasks: write (quality text), fast, translate, vision, long (huge context).
Providers and models live in free_llm/providers.json (priority order). A provider is used when its
key secret is set in the environment, or when it is keyless (Kilo, OVHcloud, LLM7 always work).
On a rate limit, quota, outage or bad model it moves to the next one, so the free quotas add up.
No third-party packages (urllib only).

CLI:  python3 -m free_llm.router "your prompt" [--task write] [--system "..."] [--json] [--max 2048]
"""
import json, os, re, sys, time, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
UA = 'world-countries-motion-free-llm/1.0'


def load_providers():
    with open(os.path.join(HERE, 'providers.json'), encoding='utf-8') as f:
        return json.load(f)['providers']


def load_status():
    try:
        with open(os.path.join(HERE, 'status.json'), encoding='utf-8') as f:
            return {p['id']: p for p in json.load(f).get('providers', [])}
    except Exception:
        return {}


def key_for(p):
    k = os.environ.get(p['key_env'], '').strip()
    if k:
        return k
    if p.get('keyless'):
        return p.get('anon_key', '')
    return None


def is_available(p):
    if key_for(p) is None:
        return False
    return all(os.environ.get(e, '').strip() for e in p.get('extra_env', []))


def base_url(p):
    url = p['base_url']
    for e in p.get('extra_env', []):
        url = url.replace('{' + e + '}', os.environ.get(e, '').strip())
    return url.rstrip('/')


def candidates(task='write', only=None, commercial_only=False):
    """(provider, model) pairs to try, best first. Providers the daily check found broken go last."""
    status = load_status()
    provs = [p for p in load_providers() if is_available(p)]
    if only:
        provs = [p for p in provs if p['id'] in only]
    if commercial_only:
        provs = [p for p in provs if p.get('commercial', True)]
    def rank(p):
        s = status.get(p['id'], {})
        broken = 1 if s.get('ok') is False else 0
        return (broken, p['priority'])
    out = []
    for p in sorted(provs, key=rank):
        good = [m['id'] for m in p['models'] if task in m.get('tags', [])]
        if not good and task in ('vision',):
            continue                      # never send images to a text-only model
        if not good:
            good = [p['models'][0]['id']]
        out += [(p, m) for m in good]
    return out


class ProviderError(Exception):
    def __init__(self, msg, code=None, fatal_for_provider=False):
        super().__init__(msg)
        self.code = code
        self.fatal_for_provider = fatal_for_provider


def call(p, model, messages, max_tokens=2048, temperature=0.7, timeout=120):
    body = {'model': model, 'messages': messages, 'max_tokens': max_tokens, 'temperature': temperature}
    headers = {'Content-Type': 'application/json', 'User-Agent': UA}
    key = key_for(p)
    if key and not (p.get('no_bearer') and not os.environ.get(p['key_env'])):
        headers['Authorization'] = 'Bearer ' + key
    req = urllib.request.Request(base_url(p) + '/chat/completions', data=json.dumps(body).encode(), headers=headers)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode('utf-8', 'replace'))
    except urllib.error.HTTPError as e:
        detail = e.read().decode('utf-8', 'replace')[:300]
        raise ProviderError(f'HTTP {e.code}: {detail}', e.code, fatal_for_provider=e.code in (401, 403))
    except Exception as e:
        raise ProviderError(f'{type(e).__name__}: {e}')
    if 'error' in data and not data.get('choices'):
        raise ProviderError(f"error: {str(data['error'])[:300]}")
    msg = (data.get('choices') or [{}])[0].get('message') or {}
    text = msg.get('content') or ''
    if isinstance(text, list):           # some providers return content parts
        text = ''.join(x.get('text', '') for x in text if isinstance(x, dict))
    text = re.sub(r'<think>.*?</think>', '', text, flags=re.S).strip()
    if not text:
        cut = (data.get('choices') or [{}])[0].get('finish_reason') == 'length'
        raise ProviderError('cut off by max_tokens (reasoning used them up)' if cut else 'empty answer',
                            'length' if cut else None)
    return {'text': text, 'provider': p['id'], 'model': model, 'seconds': round(time.time() - t0, 1),
            'usage': data.get('usage') or {}}


def extract_json(text):
    t = re.sub(r'^```(?:json)?|```$', '', text.strip(), flags=re.M).strip()
    try:
        return json.loads(t)
    except Exception:
        pass
    m = re.search(r'(\{.*\}|\[.*\])', t, flags=re.S)
    if m:
        return json.loads(m.group(1))
    raise ValueError('no JSON in answer')


def chat(prompt=None, messages=None, system=None, task='write', max_tokens=2048, temperature=0.7,
         want_json=False, only=None, commercial_only=False, timeout=120, verbose=True, max_tries=None):
    """Ask the best free model that answers. Returns {text, provider, model, seconds, usage, tried[, json]}."""
    if messages is None:
        messages = [{'role': 'user', 'content': prompt}]
    messages = list(messages)
    if want_json:
        system = ((system + '\n\n') if system else '') + 'Reply with valid JSON only, no prose, no code fences.'
    if system:
        messages = [{'role': 'system', 'content': system}] + messages
    max_tokens = max(max_tokens, 1024)   # many free models reason first; small limits return nothing
    tried, dead = [], set()
    for p, model in candidates(task, only, commercial_only):
        if p['id'] in dead:
            continue
        per = [t for t in tried if t['provider'] == p['id']]
        if len(per) >= 2:          # two models of one provider failed: move on to the next provider
            continue
        if max_tries and len({t['provider'] for t in tried}) >= max_tries:
            break
        try:
            try:
                r = call(p, model, messages, max_tokens, temperature, timeout)
            except ProviderError as e:
                if e.code != 'length':
                    raise
                r = call(p, model, messages, min(max_tokens * 4, 16000), temperature, timeout)
            if want_json:
                r['json'] = extract_json(r['text'])
            r['tried'] = tried
            if verbose:
                print(f"[free_llm] answered by {p['id']} / {model} in {r['seconds']}s", file=sys.stderr)
            return r
        except (ProviderError, ValueError) as e:
            tried.append({'provider': p['id'], 'model': model, 'error': str(e)[:200]})
            if verbose:
                print(f"[free_llm] {p['id']} / {model} failed: {str(e)[:160]}", file=sys.stderr)
            if isinstance(e, ProviderError) and e.fatal_for_provider:
                dead.add(p['id'])
    raise RuntimeError('No free provider answered. Tried: ' + json.dumps(tried, ensure_ascii=False)[:2000])


if __name__ == '__main__':
    import argparse
    a = argparse.ArgumentParser(description='Ask the free LLM router')
    a.add_argument('prompt')
    a.add_argument('--task', default='write')
    a.add_argument('--system')
    a.add_argument('--json', action='store_true')
    a.add_argument('--max', type=int, default=2048)
    a.add_argument('--only', help='comma-separated provider ids')
    o = a.parse_args()
    r = chat(o.prompt, system=o.system, task=o.task, max_tokens=o.max, want_json=o.json,
             only=o.only.split(',') if o.only else None)
    print(json.dumps(r['json'], ensure_ascii=False, indent=1) if o.json else r['text'])
