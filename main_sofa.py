import requests, os, time, urllib.parse

TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Accept': 'application/json, text/plain, */*',
    'Referer': 'https://www.sofascore.com/',
    'Origin': 'https://www.sofascore.com'
}

LIGAS = [
    'Premier League', 'LaLiga', 'Serie A', 'Bundesliga',
    'Ligue 1', 'Primeira Liga', 'Eredivisie', 'Primera Division',
    'Serie B', 'LaLiga2', 'Ligue 2', 'Championship'
]

def buscar(url_sofa):
    proxies = [
        'https://api.codetabs.com/v1/proxy?quest=' + url_sofa,
        'https://corsproxy.io/?url=' + urllib.parse.quote(url_sofa),
        'https://api.allorigins.win/raw?url=' + urllib.parse.quote(url_sofa),
        url_sofa
    ]
    for p in proxies:
        try:
            r = requests.get(p, headers=HEADERS, timeout=30)
            print(f'Tentativa {p[:40]} -> Status {r.status_code} len {len(r.text)}')
            if r.status_code == 200 and 'events' in r.text or 'statistics' in r.text:
                try:
                    return r.json()
                except:
                    continue
        except Exception as e:
            print(f'Falhou {p[:40]}: {e}')
            continue
    return {'events': [], 'statistics': []}

def enviar(msg):
    url = f'https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage'
    requests.post(url, json={'chat_id': TELEGRAM_CHAT_ID, 'text': msg, 'parse_mode': 'HTML'}, timeout=15)

def main():
    data = buscar('https://www.sofascore.com/api/v1/sport/football/events/live')
    eventos = data.get('events', [])
    print(f'Jogos ao vivo: {len(eventos)}')
    for j in eventos:
        torneio = j.get('tournament', {}).get('name', '')
        if torneio not in LIGAS:
            continue
        status = j.get('status', {}).get('type', '')
        minuto = j.get('time', {}).get('minute', 0)
        casa = j.get('homeTeam', {}).get('name', '')
        fora = j.get('awayTeam', {}).get('name', '')
        g_casa = j.get('homeScore', {}).get('current', 0)
        g_fora = j.get('awayScore', {}).get('current', 0)
        if status != 'inprogress':
            continue
        if not (10 <= minuto <= 30):
            continue
        if g_casa != 0 or g_fora != 0:
            continue
        eid = j.get('id')
        sdata = buscar(f'https://www.sofascore.com/api/v1/event/{eid}/statistics')
        stats = sdata.get('statistics', [])
        d = {}
        for grupo in stats:
            if grupo.get('period') == 'ALL':
                for s in grupo.get('groups', []):
                    for item in s.get('statisticsItems', []):
                        d[item.get('name')] = item.get('home')
                        d[item.get('name') + '_away'] = item.get('away')
        remates = d.get('Total shots', 0)
        baliza = d.get('Shots on target', 0)
        cantos = d.get('Corner kicks', 0)
        xg = d.get('Expected goals', 0)
        perigosos = d.get('Dangerous attacks', 0)
        print(f'{casa} vs {fora} {minuto} - Rem:{remates} Bal:{baliza} Cant:{cantos} xG:{xg} Perig:{perigosos}')
        if remates >= 8 and baliza >= 2 and cantos >= 3 and float(xg or 0) >= 0.60 and perigosos >= 20:
            enviar(f'SINAL {casa} vs {fora} {minuto} 0-0 Rem:{remates} Bal:{baliza} Cant:{cantos} xG:{xg} Perig:{perigosos}')
            print('SINAL ENVIADO')
    print('Fim')

if __name__ == '__main__':
    main()
