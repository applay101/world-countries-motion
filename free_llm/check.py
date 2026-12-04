"""Daily check of every free LLM provider. Writes free_llm/status.json and free_llm/STATUS.md (Persian).

- Probes each provider that has its key secret (or is keyless) with a tiny prompt.
- Lists the ones still missing a key, with the sign-up link.
- Downloads the upstream list (github.com/mnfst/awesome-free-llm-apis data.json) to free_llm/catalog.json
  and flags providers or models that are new upstream, so the setup never goes stale.
Run by .github/workflows/free-llm-status.yml (daily, on demand, and when providers.json changes).
"""
import json, os, sys, time, urllib.request
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from free_llm.router import load_providers, is_available, call, ProviderError, HERE  # noqa: E402

UPSTREAM = 'https://raw.githubusercontent.com/mnfst/awesome-free-llm-apis/main/data.json'
PROBE = [{'role': 'user', 'content': 'Reply with exactly one word: OK'}]


def probe(p):
    errs = []
    for m in p['models'][:3]:
        try:
            r = call(p, m['id'], PROBE, max_tokens=300, temperature=0, timeout=60)
            return {'ok': True, 'model': r['model'], 'seconds': r['seconds'], 'errors': errs}
        except ProviderError as e:
            errs.append(f"{m['id']}: {str(e)[:160]}")
            if e.fatal_for_provider:
                break
        time.sleep(2)
    return {'ok': False, 'model': None, 'seconds': None, 'errors': errs}


def upstream_news(providers, skipped=()):
    try:
        req = urllib.request.Request(UPSTREAM, headers={'User-Agent': 'free-llm-check'})
        data = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
    except Exception as e:
        return {'error': str(e)[:200]}
    with open(os.path.join(HERE, 'catalog.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    ours = {p['base_url'].split('/')[2]: p for p in providers}
    new_providers, new_models = [], []
    for up in data.get('providers', []):
        host = (up.get('baseUrl') or '').split('/')[2] if up.get('baseUrl') else ''
        mine = ours.get(host)
        if not mine:
            if up['name'] in skipped:
                continue
            new_providers.append({'name': up['name'], 'url': up.get('url'), 'about': up.get('description', '')[:200]})
            continue
        known = {m['id'] for m in mine['models']}
        for m in up.get('models', []):
            if m.get('id') and m['id'] not in known:
                new_models.append({'provider': mine['id'], 'model': m['id'], 'modality': m.get('modality'),
                                   'limit': m.get('rateLimit')})
    return {'last_updated': data.get('lastUpdated'), 'new_providers': new_providers, 'other_models': new_models}


def main():
    providers = load_providers()
    with open(os.path.join(HERE, 'providers.json'), encoding='utf-8') as f:
        skipped = {x['name'] for x in json.load(f).get('skipped', [])}
    rows = []
    for p in sorted(providers, key=lambda x: x['priority']):
        row = {'id': p['id'], 'name': p['name'], 'priority': p['priority'], 'key_env': p['key_env'],
               'extra_env': p.get('extra_env', []), 'keyless': bool(p.get('keyless')), 'signup': p['signup'],
               'limits': p.get('limits', ''), 'commercial': p.get('commercial', True)}
        if not is_available(p):
            row.update({'available': False, 'ok': None})
        else:
            row.update({'available': True, **probe(p)})
        print(f"{p['id']:12} available={row['available']} ok={row.get('ok')} {row.get('model') or ''} "
              f"{'; '.join(row.get('errors') or [])[:200]}")
        rows.append(row)
    now = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    status = {'checked_at': now, 'working': [r['id'] for r in rows if r.get('ok')], 'providers': rows,
              'upstream': upstream_news(providers, skipped)}
    with open(os.path.join(HERE, 'status.json'), 'w', encoding='utf-8') as f:
        json.dump(status, f, ensure_ascii=False, indent=1)

    L = [f'# وضعیت توکن‌های رایگان (Free LLM status)', '', f'آخرین بررسی: **{now}**', '',
         f"سرویس‌های فعال الان: **{len(status['working'])}** از {len(rows)}", '',
         '| ترتیب | سرویس | وضعیت | مدلی که جواب داد | سهمیه رایگان |', '|---|---|---|---|---|']
    for r in rows:
        if r['ok']:
            st = f"✅ فعال ({r['seconds']}s)"
        elif r['available']:
            st = '⚠️ کلید هست ولی جواب نداد'
        else:
            st = f"🔑 کلید لازم: `{r['key_env']}`" + (f" + `{'`, `'.join(r['extra_env'])}`" if r['extra_env'] else '')
        L.append(f"| {r['priority']} | [{r['name']}]({r['signup']}) | {st} | {r.get('model') or '—'} | {r['limits']} |")
    bad = [r for r in rows if r['available'] and not r['ok']]
    if bad:
        L += ['', '## خطاها', ''] + [f"- **{r['name']}**: {'; '.join(r['errors'])[:300]}" for r in bad]
    up = status['upstream']
    if up.get('new_providers'):
        L += ['', '## سرویس‌های جدید در لیست اصلی (هنوز وصل نشده)', '']
        L += [f"- [{n['name']}]({n['url']}): {n['about']}" for n in up['new_providers']]
    def has(*ks):
        return all(os.environ.get(k, '').strip() for k in ks)
    media = [('عکس', 'Cloudflare FLUX.1 schnell (~150 عکس در روز)', has('CF_API_TOKEN', 'CF_ACCOUNT_ID'), 'CF_API_TOKEN + CF_ACCOUNT_ID'),
             ('عکس', 'Zhipu CogView-3-Flash', has('ZAI_API_KEY'), 'ZAI_API_KEY'),
             ('عکس', 'Pollinations (بدون کلید: ۷۶۸ پیکسل، لوگوی کوچک)', True, 'POLLINATIONS_API_KEY (اختیاری)'),
             ('ویدیو', 'Zhipu CogVideoX-Flash', has('ZAI_API_KEY'), 'ZAI_API_KEY'),
             ('ویدیو', 'Pollinations Seedance (با pollen رایگان)', has('POLLINATIONS_API_KEY'), 'POLLINATIONS_API_KEY')]
    status['media'] = [{'kind': k, 'name': n, 'ready': r, 'key': key} for k, n, r, key in media]
    with open(os.path.join(HERE, 'status.json'), 'w', encoding='utf-8') as f:
        json.dump(status, f, ensure_ascii=False, indent=1)
    L += ['', '## عکس و ویدیو رایگان', '', '| نوع | سرویس | آماده؟ | کلید |', '|---|---|---|---|']
    L += [f"| {k} | {n} | {'✅' if r else '🔑'} | `{key}` |" for k, n, r, key in media]
    L += ['', 'کلید جدید: Settings → Secrets and variables → Actions → New repository secret (اسم دقیق ستون بالا).',
          'بعد Actions → Free LLM status → Run workflow.']
    with open(os.path.join(HERE, 'STATUS.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(L) + '\n')
    print('working:', status['working'])


if __name__ == '__main__':
    main()
