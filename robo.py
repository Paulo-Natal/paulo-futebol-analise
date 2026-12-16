import requests
import os
import re
import json

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

def enviar(msg):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": CHAT_ID, "text": msg})

# Carrega jogos já avisados
try:
    with open("alertados.json", "r") as f:
        alertados = set(json.load(f))
except:
    alertados = set()

url = "https://site.api.espn.com/apis/site/v2/sports/soccer/scoreboard?limit=1000"
dados = requests.get(url, timeout=20).json()

novos = 0

for jogo in dados.get("events", []):
    status = jogo.get("status", {})
    if status.get("type", {}).get("state") != "in":
        continue

    minuto_txt = status.get("displayClock", "0'")
    nums = re.findall(r"\d+", minuto_txt)
    minuto = int(nums[0]) if nums else 0

    liga = jogo.get("league", {}).get("name", "Futebol")
    comp = jogo["competitions"][0]["competitors"]
    casa = next(c for c in comp if c["homeAway"] == "home")
    fora = next(c for c in comp if c["homeAway"] == "away")
    gols_casa = int(casa.get("score", 0))
    gols_fora = int(fora.get("score", 0))
    jogo_id = str(jogo.get("id"))

    print(f"{liga}: {casa['team']['displayName']} {gols_casa}-{gols_fora} {fora['team']['displayName']} | {minuto}'")

    if gols_casa == 1 and gols_fora == 1 and minuto <= 30:
        if jogo_id not in alertados:
            alertados.add(jogo_id)
            novos += 1
            enviar(f"⚽ 1-1 até 30'\n{liga}\n{casa['team']['displayName']} 1-1 {fora['team']['displayName']} | {minuto}'")
        else:
            print("Já avisado, a ignorar")

# Guarda a lista atualizada
with open("alertados.json", "w") as f:
    json.dump(list(alertados), f)

print(f"Fim da ronda - {novos} novos avisos")
