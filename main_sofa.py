import os, json, requests
from datetime import datetime, timezone, timedelta

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("ID_DO_CHAT_DO_TELEGRAM")
ARQUIVO = "ja_enviados.json"

LIGAS_FIXAS = [
    "eng.1","esp.1","ita.1","ger.1","fra.1","por.1","ned.1","bel.1",
    "sco.1","tur.1","gre.1","sui.1","aut.1","den.1","swe.1","nor.1",
    "pol.1","cze.1","cro.1","ukr.1","rus.1","bra.1","arg.1","chi.1",
    "mex.1","usa.1","col.1"
]

def enviar(msg):
    if not TELEGRAM_TOKEN or not CHAT_ID:
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    try:
        requests.post(url, json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "HTML"}, timeout=15)
    except Exception as e:
        print("Erro Telegram:", e)

def carregar_enviados():
    try:
        with open(ARQUIVO, "r") as f:
            return json.load(f)
    except:
        return []

def salvar_enviados(lista):
    with open(ARQUIVO, "w") as f:
        json.dump(lista, f)

def buscar_eventos():
    eventos = []
    # 1. Scorepanel
    for url in [
        "https://site.api.espn.com/apis/site/v2/sports/soccer/scorepanel?limit=250",
        "https://site.api.espn.com/apis/site/v2/sports/soccer/scorepanel?lang=pt&region=pt&limit=250"
    ]:
        try:
            r = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
            data = r.json()
            for sport in data.get("sports", []):
                for league in sport.get("leagues", []):
                    for ev in league.get("events", []):
                        eventos.append(ev)
            print(f"Scorepanel -> {len(eventos)}")
            if len(eventos) > 5:
                break
        except Exception as e:
            print("Erro scorepanel:", e)

    # 2. Plano B
    if len(eventos) < 5:
        print("Scorepanel fraco, a usar ligas fixas")
        vistos = set(e.get("id") for e in eventos)
        for liga in LIGAS_FIXAS:
            try:
                url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{liga}/scoreboard"
                r = requests.get(url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
                data = r.json()
                qtd = 0
                for ev in data.get("events", []):
                    if ev.get("id") not in vistos:
                        eventos.append(ev)
                        vistos.add(ev.get("id"))
                        qtd += 1
                        # DEBUG ESPECIAL PARA O CHILE
                        if liga == "chi.1":
                            comp = ev.get("competitions", [{}])[0]
                            nomes = [c.get("team", {}).get("displayName") for c in comp.get("competitors", [])]
                            st = ev.get("status", {})
                            print(f"DEBUG CHI: {nomes} | date ESPN: {ev.get('date')} | state: {st.get('type', {}).get('state')} | clock: {st.get('displayClock')} | id: {ev.get('id')}")
                if qtd > 0:
                    print(f"  {liga}: +{qtd} jogos")
            except Exception as e:
                print(f"  {liga} erro: {e}")
    print(f"Total eventos na ESPN: {len(eventos)}")
    print(f"AGORA UTC: {datetime.now(timezone.utc)}")
    return eventos

def esta_ao_vivo(ev):
    status = ev.get("status", {})
    state = status.get("type", {}).get("state", "")
    if state == "in":
