"""Weekly Persian report RADAR.md: library growth, free tokens, new tool versions, and the week's breakout videos.
Run after radar/tools.py and radar/trends.py (see .github/workflows/radar.yml).
"""
import datetime, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda *p: (json.load(open(os.path.join(ROOT, *p))) if os.path.exists(os.path.join(ROOT, *p)) else None)


def counts():
    stk = len([f for f in os.listdir(os.path.join(ROOT, 'library', 'stickers')) if f.endswith('.png')])
    cat = J('library', 'catalog.json') or {}
    return {'stickers': stk, 'broll': len(J('library', 'broll', 'index.json') or []),
            'anim': len(J('library', 'animated-emoji', 'index.json') or {}), 'fluent3d': len(J('library', 'fluent-3d', 'index.json') or []),
            'captioned': len(cat), 'ideas_with_footage': len(J('library', 'broll', 'prefetch.json') or {}),
            'pictures': sum(1 for e in (J('library', 'broll', 'index.json') or []) if e.get('kind') == 'picture'),
            'sfx': sum(1 for e in (J('library', 'audio', 'index.json') or []) if e['kind'] == 'sfx'),
            'music': sum(1 for e in (J('library', 'audio', 'index.json') or []) if e['kind'] == 'music'),
            'models': len(J('library', 'models', 'index.json') or {}),
            'facts': len((J('library', 'facts', 'countries.json') or {}).get('countries', {}))}


def fa(n):
    return str(n).translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))


def main():
    state = J('radar', 'state.json') or {}
    now, before = counts(), state.get('counts', {})
    d = lambda k: (f" (+{fa(now[k] - before[k])})" if k in before and now[k] > before[k] else '')
    today = datetime.date.today().isoformat()
    L = [f'# 📡 رادار هفتگی کانال', '', f'تاریخ: **{today}**', '', '## 📚 کتابخونه', '',
         f"- استیکر: **{fa(now['stickers'])}**{d('stickers')}",
         f"- فیلم واقعی (b-roll): **{fa(now['broll'])}** کلیپ{d('broll')}، برای {fa(now['ideas_with_footage'])} ایده‌ی صف از قبل آماده",
         f"- ایموجی متحرک: **{fa(now['anim'])}**{d('anim')} · آیکون سه‌بعدی: {fa(now['fluent3d'])}",
         f"- تصویر آزاد تاریخی (نقاشی، نقشه‌ی قدیمی): **{fa(now['pictures'])}**{d('pictures')}",
         f"- افکت صوتی: **{fa(now['sfx'])}**{d('sfx')} · موزیک: **{fa(now['music'])}**{d('music')}",
         f"- مدل سه‌بعدی: **{fa(now['models'])}**{d('models')} · آمار رسمی: **{fa(now['facts'])}** کشور",
         f"- توضیح‌دار برای جستجو: **{fa(now['captioned'])}**{d('captioned')} (جستجو: `python3 pipeline/find_asset.py \"...\"`)"]
    st = J('free_llm', 'status.json') or {}
    if st:
        L += ['', '## 🔑 توکن‌های رایگان', '', f"- سرویس‌های متنی فعال: **{fa(len(st.get('working', [])))}** از {fa(len(st.get('providers', [])))} ({', '.join(st.get('working', []))})"]
        bad = [p['name'] for p in st.get('providers', []) if p.get('available') and not p.get('ok')]
        if bad:
            L.append('- ⚠️ کلید دارن ولی جواب ندادن: ' + '، '.join(bad))
        newp = (st.get('upstream') or {}).get('new_providers') or []
        if newp:
            L.append('- 🆕 سرویس رایگان تازه در لیست جهانی: ' + '، '.join(p['name'] for p in newp))
    tools = J('radar', 'tools.json') or []
    newt = [t for t in tools if t.get('new')]
    L += ['', '## 🛠 ابزارها', '']
    L += [f"- 🆕 **{t['label']}** نسخه‌ی جدید `{t['version']}` ({t['date']}) — [یادداشت]({t['url']})" for t in newt] or ['- این هفته نسخه‌ی مهم تازه‌ای نیومده.']
    L.append('- آپدیت بسته‌های npm رو Dependabot خودش به‌صورت Pull Request پیشنهاد می‌ده.')
    tr = J('radar', 'trends.json') or {}
    L += ['', '## 🔥 ترندهای هفته (یوتیوب)', '']
    if tr.get('videos'):
        row = lambda k, v: f"{k}. [{v['title']}]({v['url']}) — {v['views']:,} بازدید در ۷ روز · کانال {v['subs']:,} مشترک · {v['minutes']} دقیقه"
        lv = [v for v in tr['videos'] if v['minutes'] >= 3]; sv = [v for v in tr['videos'] if v['minutes'] < 3]
        L += ['**ویدیوهای بلند:**', ''] + ([row(k, v) for k, v in enumerate(lv[:10], 1)] or ['- این هفته موردی نبود.'])
        L += ['', '**شورتس:**', ''] + ([row(k, v) for k, v in enumerate(sv[:6], 1)] or ['- این هفته موردی نبود.'])
        if tr.get('summary_fa'):
            L += ['', '### تحلیل و ایده‌ها', '', tr['summary_fa']]
    else:
        L.append('- ' + (tr.get('note') or 'داده‌ای نیست') + ' — برای فعال شدن، کلید `YOUTUBE_API_KEY` لازمه.')
    open(os.path.join(ROOT, 'RADAR.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    state['counts'] = now
    state['last_report'] = today
    json.dump(state, open(os.path.join(ROOT, 'radar', 'state.json'), 'w'), indent=1, ensure_ascii=False)
    print('RADAR.md written')


if __name__ == '__main__':
    main()
