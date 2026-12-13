import requests, os, time

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json"
}

# Nomes dos torneios no SofaScore
LIGAS = [
    "Premier League", "LaLiga", "Serie A", "Bundesliga",
    "Ligue 1", "Primeira Liga", "Eredivisie", "Primera Division",
    "Serie B", "LaLiga2", "Ligue 2", "Eredivisie", "Championship"
]

def enviar(msg):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": msg, "parse_mode": "HTML"}, timeout=15)

def main():
    # 1. Buscar todos os jogos ao vivo
    r = requests.get("https://www.sofascore.com/api/v1/sport/football/events/live", headers=HEADERS, timeout=20)
    data = r.json()
    eventos = data.get("events", [])
    print(f"Jogos ao vivo: {len(eventos)}")

    for j in eventos:
        torneio = j.get("tournament", {}).get("name", "")
        if torneio not in LIGAS:
            continue

        status = j.get("status", {}).get("type", "")
        minuto = j.get("time", {}).get("minute", 0)
        casa = j.get("homeTeam", {}).get("name", "")
        fora = j.get("awayTeam", {}).get("name", "")
        g_casa = j.get("homeScore", {}).get("current", 0)
        g_fora = j.get("awayScore", {}).get("current", 0)

        # Filtro Robô ao Vivo: 1ª parte, 10-30 min, 0-0
        if status != "inprogress":
            continue
        if not (10 <= minuto <= 30):
            continue
        if g_casa != 0 or g_fora != 0:
            continue

        # 2. Buscar estatísticas do jogo
        eid = j.get("id")
        rs = requests.get(f"https://www.sofascore.com/api/v1/event/{eid}/statistics", headers=HEADERS, timeout=20)
        stats = rs.json().get("statistics", [])
        
        # SofaScore devolve estatísticas por período, pegamos em ALL
        d = {}
        for grupo in stats:
            if grupo.get("period") == "ALL":
                for s in grupo.get("groups", []):
                    for item in s.get("statisticsItems", []):
                        d[item.get("name")] = item.get("home")
                        d[item.get("name") + "_away"] = item.get("away")

        remates = d.get("Total shots", 0)
        baliza = d.get("Shots on target", 0)
        cantos = d.get("Corner kicks", 0)
        xg = d.get("Expected goals", 0)
        perigosos = d.get("Dangerous attacks", 0)

        print(f"{casa} vs {fora} {minuto}' - Rem:{remates} Bal:{baliza} Cant:{cantos} xG:{xg} Perig:{perigosos}")

        if remates >= 8 and baliza >= 2 and cantos >= 3 and float(xg or 0) >= 0.60 and perigosos >= 20:
            enviar(f"⚽ <b>{casa} vs {fora}</b>\n⏱ {minuto}' - 0-0\n📊 Rem:{remates} Bal:{baliza} Cant:{cantos} xG:{xg} Perig:{perigosos}")
            print("SINAL ENVIADO")

    print("Fim")

if __name__ == "__main__":
    main()
