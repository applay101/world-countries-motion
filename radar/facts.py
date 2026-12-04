"""Weekly world facts library: official numbers for every country, each with its source and year.

Writes library/facts/countries.json (ISO3 -> name, codes, capital, region, languages, currencies, borders, centre, and
"values": {key: {value, year, source, url}}) and library/facts/series/<key>.json (ISO3 -> {year: value}) for race charts.
Sources: World Bank World Development Indicators (api.worldbank.org, no key) and mledoze/countries (the REST Countries dataset, ODbL).
Look things up with pipeline/facts.py. Run by .github/workflows/radar.yml every week.
"""
import json, os, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'library', 'facts')
WB = 'https://api.worldbank.org/v2/'
IND = {  # key: (World Bank indicator, label)
    'population': ('SP.POP.TOTL', 'Population'),
    'gdp_usd': ('NY.GDP.MKTP.CD', 'GDP (current US$)'),
    'gdp_per_capita_usd': ('NY.GDP.PCAP.CD', 'GDP per capita (current US$)'),
    'gdp_growth_pct': ('NY.GDP.MKTP.KD.ZG', 'GDP growth (annual %)'),
    'land_area_km2': ('AG.LND.TOTL.K2', 'Land area (sq. km)'),
    'surface_area_km2': ('AG.SRF.TOTL.K2', 'Surface area (sq. km)'),
    'density_per_km2': ('EN.POP.DNST', 'Population density (people per sq. km of land area)'),
    'life_expectancy': ('SP.DYN.LE00.IN', 'Life expectancy at birth (years)'),
    'urban_pct': ('SP.URB.TOTL.IN.ZS', 'Urban population (% of total)'),
    'internet_pct': ('IT.NET.USER.ZS', 'Individuals using the Internet (% of population)'),
    'tourist_arrivals': ('ST.INT.ARVL', 'International tourism, number of arrivals'),
    'tourism_receipts_usd': ('ST.INT.RCPT.CD', 'International tourism, receipts (current US$)'),
    'unemployment_pct': ('SL.UEM.TOTL.ZS', 'Unemployment (% of labor force, ILO estimate)'),
    'fertility_rate': ('SP.DYN.TFRT.IN', 'Fertility rate (births per woman)'),
    'forest_pct': ('AG.LND.FRST.ZS', 'Forest area (% of land area)'),
    'co2_t_per_capita': ('EN.GHG.CO2.PC.CE.AR5', 'CO2 emissions excluding LULUCF per capita (t CO2e/capita)'),
}
SERIES = ['population', 'gdp_usd', 'gdp_per_capita_usd', 'life_expectancy', 'tourist_arrivals', 'urban_pct', 'internet_pct']


def get(url, tries=4):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'world-countries-motion facts (github.com/applay101)'})
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r)
        except Exception as e:
            if k == tries - 1:
                raise
            time.sleep(5 * (k + 1))


def wb_all(indicator, extra):
    rows, page = [], 1
    while True:
        d = get(f'{WB}country/all/indicator/{indicator}?format=json&per_page=20000&page={page}{extra}')
        if not isinstance(d, list) or len(d) < 2 or not d[1]:
            break
        rows += d[1]
        if page >= d[0].get('pages', 1):
            break
        page += 1
    return rows


def main():
    os.makedirs(os.path.join(OUT, 'series'), exist_ok=True)
    meta = get(f'{WB}country?format=json&per_page=400')[1]
    countries = {}
    for m in meta:
        if (m.get('region') or {}).get('value') == 'Aggregates':
            continue
        countries[m['id']] = {'name': m['name'], 'iso3': m['id'], 'iso2': m['iso2Code'], 'capital': m.get('capitalCity'),
                              'region': (m.get('region') or {}).get('value'), 'income': (m.get('incomeLevel') or {}).get('value'),
                              'lon': float(m['longitude']) if m.get('longitude') else None, 'lat': float(m['latitude']) if m.get('latitude') else None,
                              'values': {}}
    try:
        # mledoze/countries is the dataset REST Countries serves (ODbL); its raw file is steadier than the API
        try:
            rc = get('https://raw.githubusercontent.com/mledoze/countries/master/countries.json')
        except Exception:
            rc = get('https://restcountries.com/v3.1/all?fields=name,cca2,cca3,ccn3,capital,languages,currencies,borders,latlng,landlocked')
        if not isinstance(rc, list):
            raise ValueError(f'unexpected answer: {str(rc)[:120]}')
        for c in rc:
            x = countries.get(c.get('cca3'))
            if not x:
                continue
            x.update({'isoNum': c.get('ccn3'), 'common_name': (c.get('name') or {}).get('common'), 'languages': sorted((c.get('languages') or {}).values()),
                      'currencies': sorted(v.get('name', k) for k, v in (c.get('currencies') or {}).items()), 'borders': c.get('borders', []),
                      'landlocked': c.get('landlocked'), 'center': c.get('latlng')})
    except Exception as e:
        print('REST Countries failed (kept World Bank metadata only):', e)
    for key, (ind, label) in IND.items():
        try:
            for r in wb_all(ind, '&mrnev=1'):
                x = countries.get(r.get('countryiso3code'))
                if x is not None and r.get('value') is not None:
                    x['values'][key] = {'value': r['value'], 'year': int(r['date']), 'label': label,
                                        'source': f'World Bank WDI ({ind})', 'url': f'https://data.worldbank.org/indicator/{ind}'}
            print('ok', key)
        except Exception as e:
            print('failed', key, e)
        time.sleep(1)
    for key in SERIES:
        ind = IND[key][0]
        try:
            ser = {}
            for r in wb_all(ind, '&date=1960:2030'):
                if r.get('value') is not None and r.get('countryiso3code') in countries:
                    ser.setdefault(r['countryiso3code'], {})[r['date']] = r['value']
            json.dump({'indicator': ind, 'label': IND[key][1], 'source': f'World Bank WDI ({ind})', 'url': f'https://data.worldbank.org/indicator/{ind}',
                       'data': ser}, open(os.path.join(OUT, 'series', key + '.json'), 'w'), separators=(',', ':'))
            print('series', key, len(ser))
        except Exception as e:
            print('series failed', key, e)
    json.dump({'updated': time.strftime('%Y-%m-%d'), 'countries': countries}, open(os.path.join(OUT, 'countries.json'), 'w'), ensure_ascii=False, indent=0)
    print('facts:', len(countries), 'countries')


if __name__ == '__main__':
    main()
