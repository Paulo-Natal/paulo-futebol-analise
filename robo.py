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

LIGAS = [
    "eng.1","eng.2","eng.3","esp.1","esp.2","ita.1","ita.2","ger.1","ger.2","fra.1","fra.2",
    "por.1","ned.1","bel.1","sco.1","tur.1","gre.1","aut.1","sui.1","pol.1","cze.1","cro.1",
    "uefa.champions","uefa.europa","uefa.europa.conf","uefa.nations",
    "bra.1","mex.1","arg.1","usa.1","chi.1","col.1",
    "ksa.1","jpn.1","kor.1","ind.1","aus.1","egy.1",
    "por.cup","por.lcup","eng.fa","eng.lcup","esp.cup","ita.cup","ger.cup","fra.cup",
    "conmebol.libertadores","conmebol.sudamericana"
]

jogos = []
vistos = set()

for liga in LIGAS:
    try:
        url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{liga}/scoreboard?limit=100"
        dados = requests.get(url, timeout=15).json()
        for jogo in dados.get("events", []):
            if jogo.get("status", {}).get("type", {}).get("state") != "in":
                continue
            jid = str(jogo.get("id"))
            if jid in vistos:
                continue
            vistos.add(jid)
            status = jogo.get("status", {})
            nums = re.findall(r"\d+", status.get("displayClock", "0'"))
            minuto = int(nums[0]) if nums else 0
            comp =
