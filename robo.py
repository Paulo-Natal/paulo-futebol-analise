import requests
import os
import re
import json

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

def enviar(msg):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": CHAT_ID, "text": msg})

try:
    with open("alertados.json", "r") as f:
        alertados = set(json.load(f))
except:
    alertados = set()

jogos = []

try:
    url = "https://site.api.espn.com/apis/site/v2/sports/soccer/all/scoreboard?limit=1000"
    dados = requests.get(url, timeout=20).json()
    for jogo in dados.get("events", []):
        estado = jogo.get("status", {}).get("type", {}).get("state", "")
        if estado != "in":
            continue
        status = jogo.get("status", {})
        clock = status.get("displayClock", "0")
        nums = re.findall(r"\d+", clock)
        minuto = int(nums[0]) if nums else 0
        comps = jogo.get("competitions", [])
        if not comps:
            continue
        competidores = comps[0].get("competitors", [])
        casa = next((c for c in competidores if c.get("homeAway")=="home"), None)
        fora = next((c for c in competidores if c.get("homeAway")=="away"), None)
        if not casa or not fora:
            continue
        jogos.append({
            "id": str(jogo.get("id")),
            "liga": jogo.get("league", {}).get("name", "Futebol"),
            "casa": casa.get("team", {}).get("displayName", "Casa"),
            "fora": fora.get("team", {}).get("displayName", "Fora"),
            "gc": int(casa.get("score", 0)),
            "gf": int(fora.get("score", 0)),
            "minuto": minuto
        })
except Exception as ex:
    print(f"Falhou all: {ex}")

print(f"Total ao vivo: {len(jogos)}")
novos = 0
for j in jogos:
    print(f"{j['liga']}: {j['casa']} {j['gc']}-{j['gf']} {j['fora']} | {j['minuto']}'")
    if j['gc'] == j['gf'] and 25 <= j['minuto'] <= 35:
        if j['id'] not in alertados:
            alertados.add(j['id'])
            novos += 1
            enviar(f"🤖 ROBO EMPATE 1o TEMPO\n{j['liga']}\n{j['casa']} {j['gc']}-{j['gf']} {j['fora']} | {j['minuto']}'\nPalpite: Empate 1o Tempo")

with open("alertados.json", "w") as f:
    json.dump(list(alertados), f)

print(f"Fim da ronda - {novos} novos avisos")
