import os
import requests

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

LIGAS = {
    "eng.1": "Premier League",
    "esp.1": "LaLiga",
    "ita.1": "Serie A",
    "ger.1": "Bundesliga",
    "fra.1": "Ligue 1",
    "por.1": "Primeira Liga",
    "ned.1": "Eredivisie",
    "bra.1": "Brasileirao",
    "arg.1": "Liga Argentina",
    "usa.1": "MLS",
    "ksa.1": "Saudi Pro League",
    "eng.2": "Championship",
    "esp.2": "LaLiga2",
    "ita.2": "Serie B",
    "fra.2": "Ligue 2",
    "ger.2": "Bundesliga 2",
    "mex.1": "Liga MX",
    "jpn.1": "J-League",
    "tur.1": "Super Lig",
    "bel.1": "Belgian Pro League",
    "uefa.champions": "Liga dos Campeoes",
    "uefa.europa": "Liga Europa",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json"
}

def enviar_telegram(msg):
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        print("Sem Telegram configurado")
        return
    url = "https://api.telegram.org/bot" + TELEGRAM_TOKEN + "/sendMessage"
    try:
        requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": msg}, timeout=10)
        print("Telegram enviado")
    except Exception as e:
        print("Erro Telegram: " + str(e))

def buscar_jogos(liga_id, liga_nome):
    url = "https://site.api.espn.com/apis/site/v2/sports/soccer/" + liga_id + "/scoreboard"
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        print(liga_nome + ": Status " + str(r.status_code))
        if r.status_code != 200:
            return []
        return r.json().get("events", [])
    except Exception as e:
        print("Erro " + liga_nome + ": " + str(e))
        return []

def buscar_stats(event_id):
    url = "https://sports.core.api.espn.com/v2/sports/soccer/leagues/all/events/" + str(event_id) + "/competitions/" + str(event_id) + "/details"
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        if r.status_code != 200:
            return None
        return r.json()
    except:
        return None

def extrair_stats(details, time_casa):
    try:
        stats_list = details.get("boxscore", {}).get("teams", [])
        for t in stats_list:
            team = t.get("team", {})
            if team.get("displayName") == time_casa:
                d = {}
                for s in t.get("statistics", []):
                    d[s.get("name")] = s.get("displayValue")
                return d
        return None
    except:
        return None

def to_float(v):
    try:
        return float(str(v).replace(",", "."))
    except:
        return 0

def main():
    print("ROBO AO VIVO ESPN - 22 LIGAS")
    for liga_id, liga_nome in LIGAS.items():
        eventos = buscar_jogos(liga_id, liga_nome)
        for ev in eventos:
            try:
                status = ev.get("status", {})
                tipo = status.get("type", {})
                if not tipo.get("completed", False) and tipo.get("state") != "in":
                    continue
                minuto = status.get("displayClock", "0")
                try:
                    digitos = ""
                    for ch in minuto:
                        if ch.isdigit():
                            digitos = digitos + ch
                        else:
                            break
                    minuto_num = int(digitos or 0)
                except:
                    minuto_num = 0
                if minuto_num < 10 or minuto_num > 30:
                    continue
                comps = ev.get("competitions", [])
                if not comps:
                    continue
                comp = comps[0]
                competitors = comp.get("competitors", [])
                if len(competitors) < 2:
                    continue
                casa = None
                fora = None
                placar_casa = 0
                placar_fora = 0
                for c in competitors:
                    if c.get("homeAway") == "home":
                        casa = c.get("team", {}).get("displayName")
                        placar_casa = int(c.get("score", 0) or 0)
                    else:
                        fora = c.get("team", {}).get("displayName")
                        placar_fora = int(c.get("score", 0) or 0)
                if placar_casa != 0 or placar_fora != 0:
                    continue
                print("Analisando: " + str(casa) + " vs " + str(fora) + " " + str(minuto) + " 0-0 [" + liga_nome + "]")
                event_id = ev.get("id")
                details = buscar_stats(event_id)
                if not details:
                    continue
                stats = extrair_stats(details, casa)
                if not stats:
                    continue
                remates = to_float(stats.get("totalShots", 0))
                baliza = to_float(stats.get("shotsOnTarget", 0))
                cantos = to_float(stats.get("wonCorners", 0))
                xg = to_float(stats.get("expectedGoals", 0))
                print("Stats: Rem:" + str(remates) + " Bal:" + str(baliza) + " Cant:" + str(cantos) + " xG:" + str(xg))
                if remates >= 8 and baliza >= 2 and cantos >= 3 and xg >= 0.60:
                    msg = "SINAL " + liga_nome + "\n\n" + str(casa) + " vs " + str(fora) + "\n" + str(minuto) + " 0-0\n\nRemates: " + str(remates) + "\nBaliza: " + str(baliza) + "\nCantos: " + str(cantos) + "\nxG: " + str(xg) + "\n\nCasa a pressionar, golo proximo!"
                    enviar_telegram(msg)
                    print("SINAL ENVIADO")
            except Exception as e:
                print("Erro jogo: " + str(e))
                continue
    print("Fim")

if __name__ == "__
