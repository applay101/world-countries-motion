"""Weekly trend radar: which videos in the channel's niche exploded in the last 7 days, and why.

Searches YouTube (Data API v3, secret YOUTUBE_API_KEY, ~1,000 of the free 10,000 daily units) for the niche topics,
keeps the breakouts (views far above the channel's size), and asks a free LLM for the patterns behind them plus
5 ideas in this channel's own formats. Writes radar/trends.json; radar/report.py puts it in RADAR.md.
Without the key it writes a note and stops (the rest of the radar still runs).
"""
import datetime, json, os, re, sys, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from free_llm import chat  # noqa: E402

OUT = os.path.join(ROOT, 'radar', 'trends.json')
API = 'https://www.googleapis.com/youtube/v3/'
QUERIES = ['history of the world', 'entire history of', 'every year map', 'geography explained', 'countries ranked',
           'why no other country', 'flags of the world', 'empire map', 'travel visa guide', 'countries that']


def yt(path, **q):
    q['key'] = os.environ['YOUTUBE_API_KEY'].strip()
    with urllib.request.urlopen(API + path + '?' + urllib.parse.urlencode(q), timeout=30) as r:
        return json.load(r)


def secs(iso):
    m = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', iso or '')
    return sum(int(x or 0) * k for x, k in zip(m.groups(), (3600, 60, 1))) if m else 0


def main():
    if not os.environ.get('YOUTUBE_API_KEY', '').strip():
        json.dump({'note': 'no YOUTUBE_API_KEY secret yet', 'videos': []}, open(OUT, 'w'), indent=1)
        print('trends: skipped (no YOUTUBE_API_KEY)'); return
    since = (datetime.datetime.utcnow() - datetime.timedelta(days=7)).strftime('%Y-%m-%dT%H:%M:%SZ')
    ids = {}
    for q in QUERIES:
        try:
            for it in yt('search', part='snippet', type='video', order='viewCount', publishedAfter=since, maxResults=25,
                         q=q, relevanceLanguage='en').get('items', []):
                ids.setdefault(it['id']['videoId'], q)
        except Exception as e:
            print('search failed', q, e)
    vids = []
    idl = list(ids)
    for k in range(0, len(idl), 50):
        vids += yt('videos', part='snippet,statistics,contentDetails', id=','.join(idl[k:k + 50])).get('items', [])
    chans = {}
    cl = list({v['snippet']['channelId'] for v in vids})
    for k in range(0, len(cl), 50):
        for c in yt('channels', part='statistics,snippet', id=','.join(cl[k:k + 50])).get('items', []):
            chans[c['id']] = c
    rows = []
    for v in vids:
        st, sn = v.get('statistics', {}), v['snippet']
        views = int(st.get('viewCount', 0)); c = chans.get(sn['channelId'], {})
        subs = int(c.get('statistics', {}).get('subscriberCount', 0) or 0)
        if views < 20000:
            continue
        rows.append({'title': sn['title'], 'channel': sn['channelTitle'], 'views': views, 'subs': subs,
                     'ratio': round(views / max(subs, 1000), 2), 'minutes': round(secs(v['contentDetails'].get('duration')) / 60, 1),
                     'published': sn['publishedAt'][:10], 'url': 'https://youtu.be/' + v['id'], 'query': ids[v['id']]})
    latin = lambda t: sum(c.isascii() for c in t) / max(1, len(t)) > 0.85 and not re.search(r'[ãçéíóúñ]', t.lower())
    rows = [r for r in rows if latin(r['title'])]  # English-language titles only (the channel is English)
    rows.sort(key=lambda r: (r['ratio'], r['views']), reverse=True)
    long_ = [r for r in rows if r['minutes'] >= 3][:12]
    shorts = [r for r in rows if r['minutes'] < 3][:8]
    top = long_ + shorts
    summary = ''
    if top:
        lst = '\n'.join(f"- [{'LONG' if r['minutes'] >= 3 else 'SHORT'}] {r['title']} | {r['views']:,} views in 7 days | channel {r['subs']:,} subs | {r['minutes']} min" for r in top)
        prompt = ("These YouTube videos in the world history / geography / travel niche broke out in the last 7 days "
                  "(views far above their channel size). LONG = long-form videos (the channel's main product), SHORT = Shorts (its discovery funnel):\n" + lst + "\n\nWrite in Persian (Farsi), short and practical, for the owner of an English "
                  "motion-graphics channel about countries (animated maps, rankings, history in N minutes, tutorials):\n"
                  "1) ۳ تا ۵ الگوی مشترک (فرمت، تیتر، طول، هوک) که پشت این ویدیوهاست\n"
                  "2) ۵ ایده‌ی ویدیوی جدید برای همین کانال، هر کدام با یک تیتر انگلیسی زیر ۶۰ کاراکتر و یک خط توضیح فارسی\n"
                  "Do not copy anyone's title word for word. No politics.")
        try:
            r = chat(prompt, task='write', max_tokens=1800, temperature=0.6)
            summary = r['text']
        except Exception as e:
            summary = f'(تحلیل انجام نشد: {str(e)[:120]})'
    json.dump({'since': since[:10], 'videos': top, 'summary_fa': summary, 'checked': len(rows)}, open(OUT, 'w'), indent=1, ensure_ascii=False)
    print(f'trends: {len(rows)} videos over 20K views, top ratio {top[0]["ratio"] if top else "-"}')


if __name__ == '__main__':
    main()
