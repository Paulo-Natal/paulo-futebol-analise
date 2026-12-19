import requests
import json
import os

TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

def enviar(msg):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": CHAT_ID, "text": msg}, timeout=15)

def main():
    try:
        avisados = json.load(open("avisados.json"))
    except:
        avisados = []

    novos = []

    url = "https://site.api.espn.com/apis/site/v2/sports/soccer/all/scoreboard"
    r = requests.get(url, timeout=20)
    data = r.json()

    total = 0
    for jogo in data.get("events", []):
        try:
            status = jogo.get("status", {})
            tipo = status.get("type", {}).get("state")

            # Só jogos ao vivo
            if tipo != "in":
                continue

            total += 1

            minuto = status.get("displayClock", "0'")
            minuto_num = int(''.join(filter(str.isdigit, minuto)) or 0)

            # Só entre 25 e 35 minutos
            if not (25 <= minuto_num <= 35):
                continue

            comps = jogo.get("competitions", [{}])[0]
            competidores = comps.get("competitors", [])

            casa = next((c for c in competidores if c.get("homeAway") == "home"), {})
            fora = next((c for c in competidores if c.get("homeAway") == "away"), {})

            nome_casa = casa.get("team", {}).get("displayName", "?")
            nome_fora = fora.get("team", {}).get("displayName", "?")

            gols_casa = int(casa.get("score", 0) or 0)
            gols_fora = int(fora.get("score", 0) or 0)

            print(f"{nome_casa} {gols_casa}-{gols_fora} {nome_fora} | {minuto}")

            # NOVA REGRA: só 1-1 ou 2-2
            if gols_casa != gols_fora:
                continue
            if gols_casa not in [1, 2]:
                continue

            jogo_id = jogo.get("id")
            chave = f"{jogo_id}-{gols_casa}-{gols_fora}"

            if chave in avisados:
                continue

            liga = jogo.get("league", {}).get("name", "Futebol")
            msg = f"🤖 ROBO EMPATE 1o TEMPO\n{liga}\n{nome_casa} {gols_casa}-{gols_fora} {nome_fora} | {minuto}\nPalpite: Empate 1o Tempo"
            enviar(msg)
            avisados.append(chave)
            novos.append(chave)

        except Exception as e:
            print("Erro num jogo:", e)
            continue

    print(f"Total ao vivo: {total}")
    print(f"Fim da ronda - {len(novos)} novos avisos")
    json.dump(avisados, open("avisados.json", "w"))

if __name__ == "__main__":
    main()
