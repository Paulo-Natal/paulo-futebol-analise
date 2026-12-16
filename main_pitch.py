import os, json, requests
from datetime import datetime, timezone

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
API_KEY = os.getenv("PITCHAPI_API_KEY")
BASE = "https://api.pitchapi.dev/v1"
HEADERS = {"X-API-KEY": API_KEY or ""}
ARQUIVO = "ja_enviados.json"

def enviar(msg):
    if not TELEGRAM_TOKEN or not CHAT_ID:
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage",
            json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "HTML"},
            timeout=15
        )
    except Exception as e:
        print("Erro Telegram:", e)

def carregar():
    try:
        with open(ARQUIVO) as f:
            dados = json.load(f)
            return set(dados)
    except Exception:
        return set()

def salvar(dados_set):
    with open(ARQUIVO, "w") as f:
        json.dump(list(dados_set), f)

def get(url):
    r = requests.get(url, headers=HEADERS, timeout=20)
    print(url, r.status_code)
    if r.status_code != 200:
        print(r.text[:400])
        return {}
    resposta = r.json()
    if isinstance(resposta, dict) and "data" in resposta:
        return resposta["data"]
    return resposta

def parse_stats(stats_data):
    posse = {"home": 0, "away": 0}
    remates = {"home": 0, "away": 0}
    cantos = {"home": 0, "away": 0}
    periods = []
    if isinstance(stats_data, dict):
        periods = stats_data.get("periods", []) or []
    for per in periods:
        for g in per.get("groups", []):
            for it in g.get("items", []):
                key = str(it.get("key", "")).lower()
                vals = it.get("values", {}) or {}
                hv = 0
                av = 0
                if isinstance(vals, dict):
                    hv = vals.get("home", 0) or 0
                    av = vals.get("away", 0) or 0
                elif isinstance(vals, list) and len(vals) >= 2:
                    hv = vals[0]
                    av = vals[1]
                try:
                    hv = float(hv)
                except Exception:
                    hv = 0
                try:
                    av = float(av)
                except Exception:
                    av = 0
                if "possession" in key:
                    posse["home"] = hv
                    posse["away"] = av
                elif "shot" in key and "total" in key:
                    remates["home"] = hv
                    remates["away"] = av
                elif "corner" in key:
                    cantos["home"] = hv
                    cantos["away"] = av
    return posse, remates, cantos

def main():
    print("KEY presente?", bool(API_KEY))
    enviados = carregar()
    hoje = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    dados_dia = get(BASE + "/date/" + hoje + "?status=all")
    jogos = []
    if isinstance(dados_dia, dict):
        jogos = dados_dia.get("matches", [])
    elif isinstance(dados_dia, list):
        jogos = dados_dia
    print("Total eventos:", len(jogos))
    for jg in jogos:
        print("JOGO:", jg.get("home_team", {}).get("name"), "vs", jg.get("away_team", {}).get("name"), "-", jg.get("status"))
    for jogo in jogos:
        try:
            mid = str(jogo.get("id", ""))
            if not mid or mid in enviados:
                continue
            status = str(jogo.get("status", "")).lower()
            if status == "finished":
                continue
            live_check = get(BASE + "/matches/" + mid + "/live")
            print("DEBUG LIVE RAW:", live_check)
            if not isinstance(live_check, dict):
                continue
            if not live_check.get("live"):
                continue
            home = jogo.get("home_team", {}) or {}
            away = jogo.get("away_team", {}) or {}
            nome_casa = home.get("name", "Casa")
            nome_fora = away.get("name", "Fora")
            gols_casa = int(jogo.get("score_home") or 0)
            gols_fora = int(jogo.get("score_away") or 0)
            if gols_casa != 0 or gols_fora != 0:
                continue
            live = live_check
            minuto = 0
            if isinstance(live, dict):
                minuto = live.get("minute") or live.get("clock") or live.get("elapsed") or 0
                try:
                    minuto = int(minuto)
                except Exception:
                    minuto = 0
            print("A analisar:", nome_casa, gols_casa, "-", gols_fora, nome_fora, "|", minuto)
            if not (5 <= minuto <= 30):
                continue
            stats_data = get(BASE + "/matches/" + mid + "/stats")
            posse, remates, cantos = parse_stats(stats_data)
            liga = (jogo.get("league", {}) or {}).get("name", "Liga")
            for lado, key, nome in [("CASA", "home", nome_casa), ("FORA", "away", nome_fora)]:
                p = posse[key]
                rr = remates[key]
                cc = cantos[key]
                print(lado, nome, "Posse", p, "Remates", rr, "Cantos", cc)
                if p >= 55 and rr >= 4 and cc >= 2:
                    msg = "🔥 <b>SINAL AO VIVO - " + lado + "</b>\n\n🏆 " + liga + "\n⚽ " + nome_casa + " 0-0 " + nome_fora + "\n⏱️ " + str(minuto) + "'\n\n📊 <b>" + nome + "</b> a amassar:\nPosse: " + str(int(p)) + "%\nRemates: " + str(int(rr)) + "\nCantos: " + str(int(cc)) + "\n\n👉 Próximo golo: " + nome
                    enviar(msg)
                    enviados.add(mid)
                    salvar(enviados)
                    break
        except Exception as e:
            print("Erro jogo:", e)
            continue
    salvar(enviados)
    print("Fim da ronda")

if __name__ == "__main__":
    main()
