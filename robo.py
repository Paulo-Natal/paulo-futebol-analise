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
    "eng.1","eng.2","esp.1","esp.2","ita.1","ger.1","fra.1","por.1",
    "ned.1","bel.1","sco.1","tur.1","gre.1","aut.1","sui.1",
    "uefa.champions","uefa.europa","uefa.europa.conf",
    "bra.1","mex.1","arg.1","usa.1",
    "ksa.1","jpn.1","kor.1","ind.1","aus.1",
    "por.cup","por.lcup","eng.fa","eng.lcup","esp.cup","ita.cup","ger.cup",
    "conmebol.libertadores","conmebol.sudamericana"
]

jogos = []
vistos = set()

for liga in LIGAS:
    try:
        url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{liga}/scoreboard?limit=100"
        dados = requests.get(url, timeout=15).json()
        lista_jogos = dados.get("events", [])
        for jogo in lista_jogos:
            estado = jogo.get("status", {}).get("type", {}).get("state", "")
            if estado != "in":
                continue
            jid = str(jogo.get("id"))
            if jid in vistos:
                continue
            vistos.add(jid)
            status = jogo.get("status", {})
            clock = status.get("displayClock", "0")
            nums = re.findall(r"\d+", clock)
            minuto = 0
            if len(nums) > 0:
                minuto = int(nums[0])
            comps = jogo.get("competitions", [])
            if len(comps) == 0:
                continue
            competidores = comps[0].get("competitors", [])
            casa = None
            fora = None
            for c in competidores:
                if c.get("homeAway") == "home":
                    casa = c
                if c.get("homeAway") == "away":
                    fora = c
            if casa is None or fora is None:
                continue
            nome_liga = jogo.get("league", {}).get("name", liga)
            nome_casa = casa.get("team", {}).get("displayName", "Casa")
            nome_fora = fora.get("team", {}).get("displayName", "Fora")
            gol_casa = int(casa.get("score", 0))
            gol_fora = int(fora.get("score", 0))
            jogos.append({
                "id": jid,
                "liga": nome_liga,
                "casa": nome_casa,
                "fora": nome_fora,
                "gc": gol_casa,
                "gf": gol_fora,
                "minuto": minuto
            })
    except Exception as ex:
        print(f"Falhou {liga}: {ex}")

print(f"Total ao vivo: {len(jogos)}")
novos = 0
for j in jogos:
    print(f"{j['liga']}: {j['casa']} {j['gc']}-{j['gf']} {j['fora']} | {j['minuto']}'")
    # REGRA: empate entre 25 e 35 min
    if j['gc'] == j['gf'] and j['minuto'] >= 25 and j['minuto'] <= 35:
        if j['id'] not in alertados:
            alertados.add(j['id'])
            novos += 1
            enviar(f"🤖 ROBO EMPATE 1o TEMPO\n{j['liga']}\n{j['casa']} {j['gc']}-{j['gf']} {j['fora']} | {j['minuto']}'\nPalpite: Empate 1o Tempo")
        else:
            print("Ja avisado, a ignorar")

with open("alertados.json", "w") as f:
    json.dump(list(alertados), f)

print(f"Fim da ronda - {novos} novos avisos")
