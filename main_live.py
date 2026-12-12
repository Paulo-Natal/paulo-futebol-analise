import os
import requests
import json
import time

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID") or os.getenv("ID_DO_CHAT_DO_TELEGRAM")
API_KEY = os.getenv("API_FOOTBALL_KEY") or os.getenv("CHAVE_DA_API")

LIGAS = {
    39: "Premier League",
    140: "La Liga",
    135: "Serie A",
    78: "Bundesliga",
    61: "Ligue 1",
    94: "Primeira Liga",
    88: "Eredivisie",
    203: "Super Lig",
    144: "Jupiler Pro League",
    207: "Super League Suica",
    106: "Ekstraklasa",
    2: "Liga dos Campeoes",
    3: "Liga Europa",
    15: "Conference League",
}

HEADERS = {"x-apisports-key": API_KEY}
FICHEIRO_ENVIADOS = "sent_live.json"

def enviar_telegram(mensagem):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    dados = {"chat_id": CHAT_ID, "text": mensagem, "parse_mode": "HTML"}
    r = requests.post(url, data=dados, timeout=20)
    print("Telegram:", r.status_code)
    return r.status_code == 200

def carregar_enviados():
    try:
        with open(FICHEIRO_ENVIADOS, "r") as f:
            dados = json.load(f)
        agora = int(time.time())
        limpos = {k: v for k, v in dados.items() if agora - v < 7200}
        return limpos
    except:
        return {}

def guardar_enviados(dados):
    with open(FICHEIRO_ENVIADOS, "w") as f:
        json.dump(dados, f)

def buscar_estatisticas(fixture_id):
    try:
        url = "https://v3.football.api-sports.io/fixtures/statistics"
        r = requests.get(url, headers=HEADERS, params={"fixture": fixture_id}, timeout=20)
        resp = r.json().get("response", [])
        if not resp:
            return None
        totais = {
            "Total Shots": 0,
            "Shots on Goal": 0,
            "Corner Kicks": 0,
            "Dangerous Attacks": 0,
            "Expected Goals": 0.0,
            "Big Chances": 0,
        }
        for equipa in resp:
            for s in equipa.get("statistics", []):
                tipo = s.get("type")
                valor = s.get("value")
                if valor is None:
                    continue
                if tipo in totais:
                    try:
                        totais[tipo] += float(valor)
                    except:
                        pass
        return totais
    except Exception as e:
        print(f"Erro stats {fixture_id}: {e}")
        return None

def principal():
    enviados = carregar_enviados()
    print(f"Jogos já alertados: {list(enviados.keys())}")
    url = "https://v3.football.api-sports.io/fixtures"
    r = requests.get(url, headers=HEADERS, params={"live": "all"}, timeout=20)
    dados = r.json()
    print("Jogos ao vivo:", len(dados.get("response", [])))
    for j in dados.get("response", []):
        id_liga = j["league"]["id"]
        if id_liga not in LIGAS:
            continue
        fixture_id = j["fixture"]["id"]
        status = j["fixture"]["status"]["short"]
        minutos = j["fixture"]["status"]["elapsed"]
        golos_casa = j["goals"]["home"]
        golos_fora = j["goals"]["away"]
        casa = j["teams"]["home"]
        fora = j["teams"]["away"]
        if str(fixture_id) in enviados:
            print(f"Já alertado, a saltar: {casa['name']} vs {fora['name']}")
            continue
        if status != "1H":
            continue
        if minutos is None or minutos < 10 or minutos > 30:
            continue
        if golos_casa != 0 or golos_fora != 0:
            continue
        stats = buscar_estatisticas(fixture_id)
        if stats is None:
            print(f"{casa['name']} vs {fora['name']} - sem estatísticas ainda")
            continue
        remates = int(stats["Total Shots"])
        remates_baliza = int(stats["Shots on Goal"])
        cantos = int(stats["Corner Kicks"])
        ataques_perigosos = int(stats["Dangerous Attacks"])
        xg = stats["Expected Goals"]
        grandes_oport = int(stats["Big Chances"])
        xg_usado = xg
        if xg == 0:
            xg_usado = round(remates_baliza * 0.35 + remates * 0.05, 2)
        grandes_oport_usado = grandes_oport
        if grandes_oport == 0 and remates_baliza >= 3:
            grandes_oport_usado = 1
        print(f"{casa['name']} vs {fora['name']} {minutos}' | Remates {remates} | Baliza {remates_baliza} | Cantos {cantos} | xG {xg_usado} | Perigosos {ataques_perigosos} | Big {grandes_oport_usado}")
        if remates < 8:
            continue
        if remates_baliza < 3:
            continue
        if cantos < 3:
            continue
        if xg_usado < 0.70:
            continue
        if ataques_perigosos < 20:
            continue
        if grandes_oport_usado < 1:
            continue
        mensagem = f"<b>🔴 AO VIVO - Over 0.5 HT</b>\n\n"
        mensagem += f"⚽ <b>{casa['name']}</b> 0-0 <b>{fora['name']}</b>\n"
        mensagem += f"{LIGAS[id_liga]} | {minutos}' 1ª parte\n\n"
        mensagem += f"📊 <b>ESTATÍSTICAS:</b>\n"
        mensagem += f"Remates: {remates} ✅\n"
        mensagem += f"Remates à baliza: {remates_baliza} ✅\n"
        mensagem += f"Cantos: {cantos} ✅\n"
        mensagem += f"xG: {xg_usado} ✅\n"
        mensagem += f"Ataques perigosos: {ataques_perigosos} ✅\n"
        mensagem += f"Grandes oportunidades: {grandes_oport_usado} ✅\n\n"
        mensagem += f"👉 <b>ENTRA AGORA - Over 0.5 HT</b>\n"
        mensagem += f"🎯 Pressão total para o 1º golo!\n"
        mensagem += f"🤖 Robô Paulo - AO VIVO"
        if enviar_telegram(mensagem):
            enviados[str(fixture_id)] = int(time.time())
            guardar_enviados(enviados)
            print(f"Guardado como enviado: {fixture_id}")

if __name__ == "__main__":
    principal()
