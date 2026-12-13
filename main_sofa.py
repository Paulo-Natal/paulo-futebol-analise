import os
import requests

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# 20 MELHORES LIGAS DO MUNDO
LIGAS = {
    "eng.1": "Premier League",
    "esp.1": "LaLiga",
    "ita.1": "Serie A",
    "ger.1": "Bundesliga",
    "fra.1": "Ligue 1",
    "por.1": "Primeira Liga",
    "ned.1": "Eredivisie",
    "bra.1": "Brasileirao",
    "arg.1": "Liga Argentina",
    "usa.1": "MLS",
    "sau.1": "Saudi Pro League",
    "eng.2": "Championship",
    "esp.2": "LaLiga2",
    "ita.2": "Serie B",
    "fra.2": "Ligue 2",
    "ger.2": "Bundesliga 2",
    "mex.1": "Liga MX",
    "jpn.1": "J-League",
    "tur.1": "Super Lig",
    "bel.1": "Belgian Pro League",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json"
}

def enviar_telegram(msg):
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        print("Sem Telegram configurado")
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    try:
        requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": msg}, timeout=10)
        print("Telegram enviado")
    except Exception as e:
        print(f"Erro Telegram: {e}")

def buscar_jogos(liga_id, liga_nome):
    url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{liga_id}/scoreboard"
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        print(f"{liga_nome}: Status {r.status_code}")
        if r.status_code != 200:
            return []
        return r.json().get("events", [])
    except Exception as e:
        print(f"Erro {liga_nome}: {e}")
        return []

def buscar_stats(event_id):
    url = f"https://sports.core.api.espn.com/v2/sports/soccer/leagues/all/events/{event_id}/competitions/{event_id}/details"
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        if r.status_code != 200:
            return None
        data = r.json()
        return data
    except:
        return None

def extrair_stats(details, time_casa):
    try:
        stats_list = details.get("boxscore", {}).get("teams", [])
        for t in stats_list:
            team = t.get("team", {})
            if team.get("displayName") == time_casa:
                d = {}
                for s in t.get("statistics", []):
                    d[s.get("name")] = s.get("displayValue")
                return d
        return None
    except:
        return None

def to_float(v):
    try:
        return float(str(v).replace(",", "."))
    except:
        return 0

def main():
    print("=== ROBO AO VIVO ESPN - 20 LIGAS ===")
    for liga_id, liga_nome in LIGAS.items():
        eventos = buscar_jogos(liga_id, liga_nome)
        for ev in eventos:
            try:
                status = ev.get("status", {})
                tipo = status.get("type", {})
                if not tipo.get("completed", False) and tipo.get("state") != "in":
                    continue
                minuto = status.get("displayClock
