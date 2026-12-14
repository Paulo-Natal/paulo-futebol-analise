import os
import json
import requests
from datetime import datetime

# --- CONFIG ---
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# Ficheiro para lembrar os jogos já enviados - persiste no GitHub
ARQUIVO_ENVIADOS = "ja_enviados.json"

# 26 ligas - códigos ESPN
LEAGUES_ESPN = {
    "eng.1": "Premier League",
    "esp.1": "LaLiga",
    "ita.1": "Serie A",
    "ger.1": "Bundesliga",
    "fra.1": "Ligue 1",
    "por.1": "Primeira Liga",
    "ned.1": "Eredivisie",
    "eng.2": "Championship",
    "esp.2": "LaLiga2",
    "ita.2": "Serie B",
    "fra.2": "Ligue 2",
    "ger.2": "Bundesliga 2",
    "bel.1": "Jupiler Pro",
    "bra.1": "Brasileirão",
    "arg.1": "Liga Argentina",
    "usa.1": "MLS",
    "mex.1": "Liga MX",
    "sau.1": "Saudi Pro League",
    "jpn.1": "J-League",
    "uefa.champions": "Champions League",
    "uefa.europa": "Europa League",
    "uefa.europa_conference": "Conference League",
    "tur.1": "Super Lig Turquia",
    "sco.1": "Premiership Escocia",
    "sui.1": "Super League Suica",
    "aut.1": "Bundesliga Austria",
}

def carregar_enviados():
    try:
        if os.path.exists(ARQUIVO_ENVIADOS):
            with open(ARQUIVO_ENVIADOS, "r") as f:
                return set(json.load(f))
    except:
        pass
    return set()

def guardar_enviados(enviados):
    try:
        with open(ARQUIVO_ENVIADOS, "w") as f:
            json.dump(list(enviados), f)
    except Exception as e:
        print("Erro ao guardar:", e)

JA_ENVIADOS = carregar_enviados()

def send_telegram(msg):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    try:
        requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": msg}, timeout=10)
        print("Telegram enviado")
    except Exception as e:
        print("Erro Telegram:", e)

def get_live_games():
    jogos = []
    for slug, nome_liga in LEAGUES_ESPN.items():
        url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard"
        try:
            r = requests.get(url, timeout=10)
            data = r.json()
            for ev in data.get("events", []):
                status = ev.get("status", {}).get("type", {}).get("state")
                if status != "in":
                    continue
                jogos.append((slug, nome_liga, ev))
        except Exception as e:
            print(f"Erro {slug}:", e)
    return jogos

def get_stats(event_id, slug):
    url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/summary?event={event_id}"
    try:
        r = requests.get(url, timeout=10)
        data = r.json()
        stats = {}
        for team in data.get("boxscore", {}).get("teams", []):
            team_id = team.get("team", {}).get("id")
            d = {}
            for s in team.get("statistics", []):
                d[s.get("name")] = s.get("displayValue")
            stats[team_id] = d
        return stats
    except Exception as e:
        print("Erro stats:", e)
        return {}

def to_num(v):
    if v is None:
        return 0
    try:
        return float(str(v).replace("%", ""))
    except:
        return 0

def check_sinal(stats_casa, stats_fora, minuto, golos_casa, golos_fora):
    if not (5 <= minuto <= 30):
        return None
    if golos_casa != 0 or golos_fora != 0:
        return None

    def analisa_time(stats, nome, is_casa):
        ataques = to_num(stats.get('attacks', stats.get('totalAttacks', 0)))
        rem_baliza = to_num(stats.get('shotsOnTarget', 0))
        rem_total = to_num(stats.get('totalShots', 0))
        if rem_total == 0:
            rem_total = rem_baliza + to_num(stats.get('shotsOffTarget', 0))
        cantos = to_num(stats.get('wonCorners', stats.get('cornersWon', stats.get('cornerKicks', 0))))
        posse = to_num(stats.get('possessionPct', stats.get('possession', 0)))

        if ataques < minuto * 2:
            return None
        if rem_total < 5:
            return None
        if cantos < 3:
            return None
        if posse < 60:
            return None

        return {
            'time': nome,
            'is_casa': is_casa,
            'minuto': minuto,
            'ataques': int(ataques),
            'remates': int(rem_total),
            'cantos': int(cantos),
            'posse': int(posse),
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
    print(f"Jogos ja enviados antes: {len(JA_ENVIADOS)}")
    jogos = get_live_games()
    print(f"Jogos ao vivo nas 26 ligas: {len(jogos)}")

    for slug, liga, ev in jogos:
        event_id = ev.get("id")
        if event_id in JA_ENVIADOS:
            print(f"Ja enviado, a saltar: {event_id}")
            continue

        comp = ev.get("competitions", [{}])[0]
        minuto = comp.get("status", {}).get("displayClock")
        try:
            minuto = int(str(minuto).replace("'", ""))
        except:
            continue

        if not (5 <= minuto <= 30):
            continue

        competitors = comp.get("competitors", [])
        if len(competitors) < 2:
            continue
        casa_obj = next((c for c in competitors if c.get("homeAway") == "home"), competitors[0])
        fora_obj = next((c for c in competitors if c.get("homeAway") == "away"), competitors[1])

        casa = casa_obj.get("team", {}).get("displayName")
        fora = fora_obj.get("team", {}).get("displayName")
        golos_casa = int(float(casa_obj.get("score", 0) or 0))
        golos_fora = int(float(fora_obj.get("score", 0) or 0))

        if golos_casa != 0 or golos_fora != 0:
            continue

        stats = get_stats(event_id, slug)
        if len(stats) < 2:
            continue

        casa_id = casa_obj.get("team", {}).get("id")
        fora_id = fora_obj.get("team", {}).get("id")
        stats_casa = stats.get(casa_id, {})
        stats_fora = stats.get(fora_id, {})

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
                f"⚡ {sinal['ataques']} ataques | {sinal['posse']}% posse\n"
                f"➡️ Próximo golo: {nome_time}"
            )
            send_telegram(msg)
            JA_ENVIADOS.add(event_id)
            guardar_enviados(JA_ENVIADOS)
            print(f"SINAL: {nome_time} - {minuto}' - GUARDADO, nao repete")

    print("Fim da ronda")

if __name__ == "__main__":
    main()
