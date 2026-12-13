import requests, os

TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')

LIGAS = {
    'eng.1': 'Premier League',
    'esp.1': 'LaLiga',
    'ita.1': 'Serie A',
    'ger.1': 'Bundesliga',
    'fra.1': 'Ligue 1',
    'por.1': 'Primeira Liga',
    'ned.1': 'Eredivisie',
    'esp.2': 'LaLiga2',
    'eng.2': 'Championship',
    'ita.2': 'Serie B',
    'fra.2': 'Ligue 2'
}

def enviar(msg):
    url = f'https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage'
    requests.post(url, json={'chat_id': TELEGRAM_CHAT_ID, 'text': msg, 'parse_mode': 'HTML'}, timeout=15)

def main():
    for codigo, nome_liga in LIGAS.items():
        try:
            url = f'https://site.api.espn.com/apis/site/v2/sports/soccer/{codigo}/scoreboard'
            r = requests.get(url, timeout=20)
            print(f'{nome_liga}: Status {r.status_code}')
            data = r.json()
            eventos = data.get('events', [])
            print(f'{nome_liga}: Jogos {len(eventos)}')
            for ev in eventos:
                comp = ev.get('competitions', [{}])[0]
                status = comp.get('status', {}).get('type', {}).get('state', '')
                minuto = comp.get('status', {}).get('displayClock', '0')
                try:
                    minuto_num = int(str(minuto).replace("'", '').split('+')[0])
                except:
                    minuto_num = 0
                competidores = comp.get('competitors', [])
                if len(competidores) < 2:
                    continue
                casa = competidores[0].get('team', {}).get('displayName', '')
                fora = competidores[1].get('team', {}).get('displayName', '')
                if competidores[0].get('homeAway') != 'home':
                    casa, fora = fora, casa
                    competidores = list(reversed(competidores))
                g_casa = competidores[0].get('score', '0')
                g_fora = competidores[1].get('score', '0')
                print(f'{casa} vs {fora} {minuto} {g_casa}-{g_fora} state {status}')
                if status != 'in':
                    continue
                if not (10 <= minuto_num <= 30):
                    continue
                if str(g_casa) != '0' or str(g_fora) != '0':
                    continue
                eid = ev.get('id')
                rs = requests.get(f'https://site.api.espn.com/apis/site/v2/sports/soccer/{codigo}/summary?event={eid}', timeout=20)
                sdata = rs.json()
                stats_list = sdata.get('boxscore', {}).get('teams', [])
                d = {}
                for t in stats_list:
                    if t.get('team', {}).get('displayName', '') == casa:
                        for s in t.get('statistics', []):
                            d[s.get('name')] = s.get('displayValue')
                print(f'Stats {casa}: {d}')
                try:
                    remates = float(str(d.get('totalShots', '0')).replace(',', '.'))
                    baliza = float(str(d.get('shotsOnTarget', '0')).replace(',', '.'))
                    cantos = float(str(d.get('wonCorners', '0')).replace(',', '.'))
                    xg = float(str(d.get('expectedGoals', '0')).replace(',', '.'))
                except:
                    continue
                if remates >= 8 and baliza >= 2 and cantos >= 3 and xg >= 0.60:
                    enviar(f'SINAL {casa} vs {fora} {minuto} 0-0 Rem:{remates} Bal:{baliza} Cant:{cantos} xG:{xg}')
                    print('SINAL ENVIADO')
        except Exception as e:
            print(f'Erro {nome_liga}: {e}')
    print('Fim')

if __name__ == '__main__':
    main()
