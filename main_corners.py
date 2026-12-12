import os
import requests

API_KEY = os.getenv("API_FOOTBALL_KEY")
TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

LIGAS = [39, 140, 135, 78, 61, 94, 2, 3]  # Premier, La Liga, Serie A, Bundesliga, Ligue 1, Primeira, Champions, Europa

HEADERS = {"x-apisports-key": API_KEY}
BASE = "https://v3.football.api-sports.io"

def send(msg):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "HTML"})

def main():
    r = requests.get(f"{BASE}/fixtures?live=all", headers=HEADERS, timeout=20)
    jogos = [j for j in r.json().get("response", []) if j["league"]["id"] in LIGAS and j["fixture"]["status"]["short"] == "1H"]

    print(f"Jogos ao vivo: {len(jogos)}")

    for j in jogos:
        minuto = j["fixture"]["status"]["elapsed"]
        gols_casa = j["goals"]["home"]
        gols_fora = j["goals"]["away"]

        # 1. Minuto 25 a 35
        if not (25 <= minuto <= 35):
            continue
        # 2. Jogo empatado, independente do placar
        if gols_casa != gols_fora:
            continue

        fid = j["fixture"]["id"]
        s = requests.get(f"{BASE}/fixtures/statistics?fixture={fid}", headers=HEADERS, timeout=20).json().get("response", [])
        if len(s) < 2:
            continue

        def get(stat_name):
            total = 0
            for t in s:
                for st in t["statistics"]:
                    if st["type"] == stat_name:
                        total += st["value"] or 0
            return total

        cantos = get("Corner Kicks")
        ataques = get("Dangerous Attacks")
        remates = get("Total Shots")

        print(f"{j['teams']['home']['name']} {gols_casa}x{gols_fora} {j['teams']['away']['name']} | {minuto}' | Cantos: {cantos} | Ataques: {ataques} | Remates: {remates}")

        # 3. Cantos 4 ou 5 | 4. Ataques 30+ | 5. Remates 9+
        if cantos in [4, 5] and ataques >= 30 and remates >= 9:
            msg = (
                f"🚨 <b>ALERTA ESCANTEIO - JOGO EMPATADO</b>\n\n"
                f"⚽ {j['teams']['home']['name']} {gols_casa} x {gols_fora} {j['teams']['away']['name']}\n"
                f"🏆 {j['league']['name']}\n"
                f"⏱️ {minuto}' - 1º Tempo - EMPATADO\n\n"
                f"📊 <b>Estatísticas (soma 2 times):</b>\n"
                f"🚩 Cantos: {cantos}\n"
                f"⚠️ Ataques Perigosos: {ataques}\n"
                f"🥅 Remates: {remates}\n\n"
                f"💡 Faltam só 2 cantos, jogo com pressão total!"
            )
            send(msg)

if __name__ == "__main__":
    main()
