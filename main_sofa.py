import requests, os, time

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://www.sofascore.com/",
    "Origin": "https://www.sofascore.com"
}

LIGAS = [
    "Premier League", "LaLiga", "Serie A", "Bundesliga",
    "Ligue 1", "Primeira Liga", "Eredivisie", "Primera Division",
    "Serie B", "LaLiga2", "Ligue 2", "Championship"
]

def enviar(msg):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": msg, "parse_mode": "HTML"}, timeout=15)

def main():
    r = requests.get("https://www.sofascore.com/api/v1/sport/football/events/live", headers=HEADERS, timeout=20)
    print(f"Status SofaScore: {r.status_code}")
    print(f"Resposta: {r.text[:500]}")
    data = r.json()
    eventos = data.get("events", [])
    print(f"Jogos ao vivo: {len(eventos)}")

    for j in eventos:
        torneio = j.get("tournament
