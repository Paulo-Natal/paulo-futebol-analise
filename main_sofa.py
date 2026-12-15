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
    vistos = set()
    def add(ev):
        if ev.get("id") not in vistos:
            eventos.append(ev)
            vistos.add(ev.get("id"))

    hoje = datetime.now(timezone.utc)

    # 1. NOVO PRINCIPAL: all/scoreboard - TODAS as ligas, sem filtro
    # É o que o site da ESPN usa, o GitHub não bloqueia
    for d in [0, 1]:
        data_str = (hoje + timedelta(days=d)).strftime("%Y%m%d")
        try:
            url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/all/scoreboard?dates={data_str}"
            r = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
            data = r.json()
            antes = len(eventos)
            for ev in data.get("events", []):
                add(ev)
            print(f"ALL scoreboard {data_str}: +{len(eventos)-antes} total {len(eventos)}")
        except Exception as e:
            print(f"Erro ALL {data_str}: {e}")

    # 2. Scorepanel como tentativa 2
    if len(eventos) < 5:
        try:
            url = "https://site.api.espn.com/apis/site/v2/sports/soccer/scorepanel?limit=250"
            r = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
            data = r.json()
            for sport in data.get("sports", []):
                for league in sport.get("leagues", []):
                    for ev in league.get("events", []):
                        add(ev)
            print(f"Scorepanel: total {len(eventos)}")
        except Exception as e:
            print("Erro scorepanel:", e)

    # 3. Último recurso: ligas fixas
    if len(eventos) < 5:
        print("A usar ligas fixas")
        for liga in LIGAS_FIXAS:
            try:
                url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{liga}/scoreboard"
                r = requests.get(url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
                data = r.json()
                for ev in data.get("events", []):
                    add(ev)
            except:
                pass

    print(f"Total eventos: {len(eventos)}")
    return eventos

def esta_ao_vivo(ev):
    status = ev.get("status", {})
    state = status.get("type", {}).get("state", "")
    if state == "in":
        return True
    if state == "pre":
        try:
            inicio = datetime.fromisoformat(ev.get("date", "").replace("Z", "+00:00"))
            agora = datetime.now(timezone.utc)
            diff = (agora - inicio).total_seconds() / 60
            if 0 <= diff <= 120:
                return True
        except:
            pass
    return False

def buscar_stats(event_id):
    try:
        url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/all/summary?event={event_id}"
        r = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
        data = r.json()
        stats = {}
        for team_stats in data.get("boxScore", {}).get("teams", []):
            team_id = str(team_stats.get("team", {}).get("id"))
            d = {}
            for s in team_stats.get("statistics", []):
                d[s.get("name")] = s.get("displayValue")
            stats[team_id] = d
        return stats
    except:
        return {}

def main():
    enviados = carregar_enviados()
    print(f"Jogos ja enviados: {len(enviados)}")
    eventos = buscar_eventos()
    ao_vivo = [ev for ev in eventos if esta_ao_vivo(ev)]
    print(f"Jogos ao vivo: {len(ao_vivo)}")
    for ev in ao_vivo:
        event_id = str(ev.get("id"))
        if event_id in enviados:
            continue
        try:
            status = ev.get("status", {})
            minuto = status.get("displayClock", "0'")
            minuto_num = int(''.join(filter(str.isdigit, minuto)) or 0)
            if minuto_num == 0:
                try:
                    inicio = datetime.fromisoformat(ev.get("date", "").replace("Z", "+00:00"))
                    minuto_num = int
