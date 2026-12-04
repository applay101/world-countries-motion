"""Look up official numbers from the facts library (library/facts, refreshed weekly from the World Bank and REST Countries).
Every number comes with its year and source, ready for a `note` field and the description's sources.

    python3 pipeline/facts.py Japan                         # everything about one country
    python3 pipeline/facts.py --rank population --n 10       # top 10 countries by a value (--asc for the bottom)
    python3 pipeline/facts.py --race population --years 1960,1980,2000,2023 --n 8   # race-scene items, ready to paste
    python3 pipeline/facts.py --keys                          # the value keys

Always say the year ("in 2023") in the script: the latest World Bank year differs by indicator and country.
Values older than 4 years are marked OLD (e.g. World Bank tourism arrivals stop around 2020): use a newer official source then.
"""
import argparse, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(ROOT, 'library', 'facts')


def load():
    p = os.path.join(F, 'countries.json')
    if not os.path.exists(p):
        sys.exit('facts library not built yet (radar/facts.py runs weekly in radar.yml)')
    return json.load(open(p))


def find(cs, q):
    q = q.lower().strip()
    for c in cs.values():
        if q in (c['iso3'].lower(), (c.get('iso2') or '').lower()) or q == c['name'].lower() or q == (c.get('common_name') or '').lower():
            return c
    return next((c for c in cs.values() if q in c['name'].lower() or q in (c.get('common_name') or '').lower()), None)


import datetime
OLD = datetime.date.today().year - 4
def age(v): return '  <- OLD DATA, find a newer official source' if v['year'] < OLD else ''


def fmt(v):
    v = float(v)
    for d, s in ((1e12, ' trillion'), (1e9, ' billion'), (1e6, ' million')):
        if abs(v) >= d:
            return f'{v / d:.2f}{s}'
    return f'{v:,.1f}' if v % 1 else f'{v:,.0f}'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('country', nargs='?')
    ap.add_argument('--rank'); ap.add_argument('--race'); ap.add_argument('--years'); ap.add_argument('--n', type=int, default=10)
    ap.add_argument('--asc', action='store_true'); ap.add_argument('--keys', action='store_true')
    a = ap.parse_args()
    lib = load(); cs = lib['countries']
    if a.keys:
        keys = sorted({k for c in cs.values() for k in c['values']})
        print('\n'.join(keys)); return
    if a.rank:
        rows = [(c['values'][a.rank]['value'], c) for c in cs.values() if a.rank in c['values']]
        rows.sort(key=lambda r: r[0], reverse=not a.asc)
        src = rows[0][1]['values'][a.rank] if rows else {}
        print(f"{src.get('label', a.rank)} - {src.get('source', '')} {src.get('url', '')}")
        for k, (v, c) in enumerate(rows[:a.n], 1):
            print(f"{k:3}. {c['name']:32} {fmt(v):>18}  ({c['values'][a.rank]['year']})  iso2={c['iso2']} isoNum={c.get('isoNum')}{age(c['values'][a.rank])}")
        return
    if a.race:
        s = json.load(open(os.path.join(F, 'series', a.race + '.json')))
        years = (a.years or '1960,1980,2000,2020').split(',')
        last = years[-1]
        rows = sorted(((d.get(last), iso) for iso, d in s['data'].items() if d.get(last) is not None), reverse=True)[:a.n]
        items = [[cs[iso]['name'], cs[iso]['iso2'].lower(), [round(s['data'][iso].get(y) or 0, 2) for y in years]] for _, iso in rows]
        print(json.dumps({'type': 'race', 'title': s['label'], 'years': years, 'items': items}, ensure_ascii=False))
        print(f"# source: {s['source']} {s['url']}")
        return
    c = find(cs, a.country or '')
    if not c:
        sys.exit('country not found')
    print(f"{c['name']} ({c['iso3']}/{c['iso2']}, isoNum {c.get('isoNum')}) capital {c.get('capital')} | {c.get('region')} | {c.get('income')}")
    if c.get('languages'):
        print('languages:', ', '.join(c['languages']), '| currencies:', ', '.join(c.get('currencies', [])), '| borders:', ', '.join(c.get('borders', [])))
    for k, v in sorted(c['values'].items()):
        print(f"  {k:22} {fmt(v['value']):>18}  ({v['year']})  {v['source']}{age(v)}")
    print('library updated', lib.get('updated'))


if __name__ == '__main__':
    main()
