import os
import requests
import time
from datetime import datetime

# --- CONFIG ---
API_KEY = os.getenv("API_FOOTBALL_KEY")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
BASE = "https://v3.football.api-sports.io"

HEADERS = {"x-apisports-key": API_KEY}

# 22 ligas do robô
LEAGUES = [
    39,  # Premier League
    140, # LaLiga
    135, # Serie A
    78,  # Bundesliga
    61,  # Ligue 1
    94,  # Primeira Liga
    88,  # Eredivisie
    40,  # Championship
    141, # LaLiga2
    136, # Serie B
    62,  # Ligue 2
    79,  # Bundesliga 2
    144, # Jupiler Pro League
    71,  # Brasileirão
    128, # Liga Argentina
    253, # MLS
    262, # Liga MX
    307, # Saudi Pro League
    98,  # J-League
    2,   # Champions League
    3,   # Europa League
    11,  # Conference League
]

# Para não repetir sinal do mesmo jogo
JA_ENVIADOS = set()

def send_telegram(msg):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    try:
        requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": msg}, timeout=10)
        print("Telegram enviado")
    except Exception as e:
        print("Erro Telegram:", e)

def get_live_fixtures():
    url = f"{BASE}/fixtures?live=all"
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        data = r.json().get("response", [])
        # Filtra só as 22 ligas
        return [f for f in data if f["league"]["id"] in LEAGUES]
    except Exception as e:
        print("Erro fixtures:", e)
        return []

def get_stats(fixture_id):
    url = f"{BASE}/fixtures/statistics?fixture={fixture_id}"
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        return r.json().get("response", [])
    except:
        return []

def parse_stats(stats_list):
    # stats_list vem [casa, fora]
    out = []
    for team_stats in stats_list:
        d = {}
        for s in team_stats.get("statistics", []):
            d[s["type"]] = s["value"]
        out.append(d)
    return out

def check_sinal(stats_casa, stats_fora, minuto, golos_casa, golos_fora):
    # NOVO CRITÉRIO
    # 5' a 30' e 0-0
    if not (5 <= minuto <= 30):
        return None
    if golos_casa != 0 or golos_fora != 0:
        return None

    def analisa_time(stats, nome, is_casa):
        def to_num(v):
            if v is None:
                return 0
            try:
                return float(v)
            except:
                return 0

        ataques = to_num(stats.get('Dangerous Attacks'))
        rem_baliza = to_num(stats.get('Shots on Goal'))
        rem_fora = to_num(stats.get('Shots off Goal'))
        cantos = to_num(stats.get('Corner Kicks'))
        xg = to_num(stats.get('Expected Goals'))

        total_remates = rem_baliza + rem_fora

        # 1 ataque perigoso por minuto
        if ataques < minuto:
            return None
        # 5+ remates
        if total_remates < 5:
            return None
        # 3+ cantos
        if cantos < 3:
            return None
        # xG 0.40+
        if xg < 0.40:
            return None

        return {
            'time': nome,
            'is_casa': is_casa,
            'minuto': minuto,
            'ataques': int(ataques),
            'remates': int(total_remates),
            'cantos': int(cantos),
            'xg': xg
        }

    sinal = analisa_time(stats_casa, 'CASA', True)
    if sinal:
        return sinal
    sinal = analisa_time(stats_fora, 'FORA', False)
    if sinal:
        return sinal
    return None

def main():
    print(f"--- A correr: {datetime.now()} ---")
    fixtures = get_live_fixtures()
    print(f"Jogos ao vivo nas 22 ligas: {len(fixtures)}")

    for f in fixtures:
        fixture_id = f["fixture"]["id"]
        minuto = f["fixture"]["status"]["elapsed"]
        if minuto is None:
            continue

        if fixture_id in JA_ENVIADOS:
            continue

        casa = f["teams"]["home"]["name"]
        fora = f["teams"]["away"]["name"]
        golos_casa = f["goals"]["home"] or 0
        golos_fora = f["goals"]["away"] or 0
        liga = f["league"]["name"]

        # Só analisa 5' a 30' e 0-0, já filtra antes de gastar API
        if not (5 <= minuto <= 30):
            continue
        if golos_casa != 0 or golos_fora != 0:
            continue

        stats_raw = get_stats(fixture_id)
        if len(stats_raw) < 2:
            continue

        stats_parsed = parse_stats(stats_raw)
        stats_casa = stats_parsed[0]
        stats_fora = stats_parsed[1]

        # Nomes reais para a mensagem
        sinal = check_sinal(stats_casa, stats_fora, minuto, golos_casa, golos_fora)
        if sinal:
            nome_time = casa if sinal['is_casa'] else fora
            lado = "CASA" if sinal['is_casa'] else "FORA"
            msg = (
                f"🚨 SINAL {lado} - {liga}\n"
                f"{casa} 0-0 {fora}\n"
                f"⏱️ {minuto}'\n"
                f"👉 {nome_time} a amassar\n"
                f"🎯 {sinal['remates']} remates | {sinal['cantos']} cantos\n"
                f"⚡ {sinal['ataques']} ataques perigosos\n"
                f"📊 xG: {sinal['xg']:.2f}\n"
                f"➡️ Próximo golo: {nome_time}"
            )
            send_telegram(msg)
            JA_ENVIADOS.add(fixture_id)
            print(f"SINAL: {nome_time} - {minuto}'")

    print("Fim da ronda")

if __name__ == "__main__":
    main()
