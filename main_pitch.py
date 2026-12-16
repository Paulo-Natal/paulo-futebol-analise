import os, json, requests
from datetime import datetime, timezone

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID") or os.getenv("ID_DO_CHAT_DO_TELEGRAM")
API_KEY = os.getenv("PITCHAPI_API_KEY")

BASE = "https://api.pitchapi.dev/v1"
HEADERS = {"X-API-KEY": API_KEY}
ARQUIVO = "ja_enviados.json"

def enviar(msg):
    if not TELEGRAM_TOKEN or not CHAT_ID:
        return
    try:
        requests.post(f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage", json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "HTML"}, timeout=15)
    except Exception as e:
        print("Erro Telegram:", e)

def carregar():
    try:
        with open(ARQUIVO) as f:
            return set(json.load(f))
    except:
        return set()

def salvar(s):
    with open(ARQUIVO, "w") as f:
        json.dump(list(s), f)

def get(url):
    r = requests.get(url, headers=HEADERS, timeout=20)
    print(url, r.status_code)
    if r.status_code != 200:
        print(r.text[:300])
        return {}
    j = r.json()
    return j.get("data", j)

def main():
    enviados = carregar()
    print(f"Ja enviados: {len(enviados)}")
    hoje = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    jogos = []
    try:
        d = get(f"{BASE}/date?date={hoje}")
        if isinstance(d, dict):
            jogos += d.get("matches", [])
        elif isinstance(d, list):
            jogos += d
    except Exception as e:
        print("Erro date:", e)
    try:
        live = get(f"{BASE}/live")
        if isinstance(live, dict):
            jogos += live.get("matches", [])
        elif isinstance(live, list):
            jogos += live
    except Exception as e:
        print("Erro live:", e)

    print(f"Total eventos: {len(jogos)}")
    vistos = set()

    for j in jogos:
        try:
            mid = str(j.get("id", ""))
            if not mid or mid in vistos:
                continue
            vistos.add(mid)
            if mid in enviados:
                continue
            status = str(j.get("status", "")).lower()
            minuto = j.get("minute") or j.get("elapsed") or j.get("current_minute") or 0
            try:
                minuto = int(minuto)
            except:
                minuto = 0
            if minuto == 0 and j.get("time_utc"):
                try:
                    inicio = datetime.fromisoformat(str(j.get("time_utc")).replace("Z", "+00:00"))
                    minuto = int((datetime.now(timezone.utc) - inicio).total_seconds() // 60)
                except:
                    pass
            home = j.get("home_team", {}) or {}
            away = j.get("away_team", {}) or {}
            nome_casa = home.get("name", "Casa")
            nome_fora = away.get("name", "Fora")
            gols_casa = j.get("score_home")
            if gols_casa is None:
                gols_casa = j.get("home_score", 0)
            gols_fora = j.get("score_away")
            if gols_fora is None:
                gols_fora = j.get("away_score", 0)
            gols_casa = int(gols_casa or 0)
            gols_fora = int(gols_fora or 0)
            liga = (j.get("league", {}) or {}).get("name", "Liga")
            print(f"A analisar: {nome_casa} {gols_casa}-{gols_fora} {nome_fora} | {minuto}' | {liga}")
            if gols_casa != 0 or gols_fora != 0:
                continue
            if not (5 <= minuto <= 30):
                continue
            if "finished" in status or "full" in status:
                continue
            stats_data = {}
            for endpoint in [f"{BASE}/matches/{mid}/stats", f"{BASE}/matches/{mid}/statistics", f"{BASE}/matches/{mid}"]:
                try:
                    sd = get(endpoint)
                    if sd:
                        stats_data = sd
                        break
                except:
                    pass
            print(f"  Stats raw: {str(stats_data)[:500]}")

            def extrai(team_key):
                posse = remates = cantos = 0
                if isinstance(stats_data, dict) and team_key in stats_data and isinstance(stats_data[team_key], dict):
                    d = stats_data[team_key]
                    posse = float(d.get("possession", d.get("possession_pct", 0)) or 0)
                    remates = int(d.get("total_shots", d.get("shots", 0)) or 0)
                    cantos = int(d.get("corners", d.get("corner_kicks", 0)) or 0)
                    return posse, remates, cantos
                lst = []
                if isinstance(stats_data, dict):
                    lst = stats_data.get("team_stats") or stats_data.get("stats") or stats_data.get("statistics") or []
                if isinstance(lst, list) and len(lst) >= 2:
                    idx = 0 if team_key == "home" else 1
                    d = lst[idx]
                    if isinstance(d, dict):
                        inner = d.get("stats", d)
                        if isinstance(inner, dict):
                            posse = float(inner.get("possession", inner.get("possessionPct", 0)) or 0)
                            remates = int(inner.get("totalShots", inner.get("total_shots", 0)) or 0)
                            cantos = int(inner.get("wonCorners", inner.get("corners", 0)) or 0)
                        elif isinstance(inner, list):
                            for s in inner:
                                n = str(s.get("name", "")).lower()
                                v = s.get("value", 0)
                                if "possession" in n:
                                    posse = float(v or 0)
                                if "totalshots" in n or "total shots" in n:
                                    remates = int(float(v or 0))
                                if "corner" in n:
                                    cantos = int(float(v or 0))
                return posse, remates, cantos

            for lado, key, nome in [("CASA", "home", nome_casa), ("FORA", "away", nome_fora)]:
                posse, remates, cantos = extrai(key)
                print(f"  {lado} {nome}: Posse {posse}% Remates {remates} Cantos {cantos}")
                if posse >= 55 and remates >= 4 and cantos >= 2:
                    msg = f"🔥 <b>SINAL AO VIVO - {lado}</b>\n\n🏆 {liga}\n⚽ {nome_casa} 0-0 {nome_fora}\n⏱️ {minuto}'\n\n📊 <b>{nome}</b> a amassar:\nPosse: {int(posse)}%\nRemates: {int(remates)}\nCantos: {int(cantos)}\n\n👉 Próximo golo: {nome}"
                    enviar(msg)
                    print(f"  ✅ SINAL ENVIADO {nome}")
                    enviados.add(mid)
                    salvar(enviados)
                    break
        except Exception as e:
            print(f"Erro {j.get('id')}: {e}")
            continue
    salvar(enviados)
    print("Fim da ronda")

if __name__ == "__main__":
    main()
