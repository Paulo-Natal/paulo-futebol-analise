import os
import json
import requests

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
ARQUIVO_ENVIADOS = "ja_enviados.json"

def carregar_enviados():
    if os.path.exists(ARQUIVO_ENVIADOS):
        with open(ARQUIVO_ENVIADOS, "r") as f:
            try:
                return set(json.load(f))
            except:
                return set()
    return set()

def salvar_enviados(enviados):
    with open(ARQUIVO_ENVIADOS, "w") as f:
        json.dump(list(enviados), f)

def enviar_telegram(msg):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    requests.post(url, data={"chat_id": TELEGRAM_CHAT_ID, "text": msg, "parse_mode": "HTML"})

def buscar_estatisticas(event_id, liga_slug):
    url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{liga_slug}/summary?event={event_id}"
    try:
        r = requests.get(url, timeout=15)
        return r.json()
    except:
        return None

def extrair_stats(summary, team_id):
    stats = {"posse": 0, "remates": 0, "cantos": 0, "ataques": 0}
    try:
        for item in summary.get("stats", []):
            if str(item.get("team", {}).get("id")) != str(team_id):
                continue
            for s in item.get("stats", []):
                nome = s.get("name", "")
                val = s.get("value", 0)
                nome_lower = nome.lower()
                if "possession" in nome_lower:
                    stats["posse"] = float(val)
                elif nome == "totalShots":
                    stats["remates"] = int(val)
                elif nome == "wonCorners":
                    stats["cantos"] = int(val)
                elif "attack" in nome_lower:
                    stats["ataques"] = int(val)
    except Exception as e:
        print(f"Erro stats: {e}")
    return stats

def buscar_todos_eventos_ao_vivo():
    # CORREÇÃO: busca todas as ligas da ESPN, sem filtrar nenhuma
    todos_eventos = []
    try:
        r = requests.get("https://site.api.espn.com/apis/site/v2/sports/soccer/leagues?lang=pt&limit=500", timeout=20)
        leagues = r.json().get("sports", [{}])[0].get("leagues", [])
        print(f"Ligas encontradas na ESPN: {len(leagues)}")
        for liga in leagues:
            slug = liga.get("slug")
            if not slug:
                continue
            try:
                rs = requests.get(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard?lang=pt&limit=500", timeout=10)
                eventos = rs.json().get("events", [])
                todos_eventos.extend(eventos)
            except:
                continue
    except Exception as e:
        print(f"Erro ao buscar ligas: {e}")
    return todos_eventos

def main():
    enviados = carregar_enviados()
    print(f"Jogos ja enviados antes: {len(enviados)}")

    todos_eventos = buscar_todos_eventos_ao_vivo()
    print(f"Total eventos na ESPN: {len(todos_eventos)}")

    jogos_ao_vivo = 0

    for evento in todos_eventos:
        try:
            comp = evento.get("competitions", [0])[0]
            status = comp.get("status", {})
            tipo = status.get("type", {}).get("state", "")
            minuto_str = status.get("displayClock", "0'")

            if tipo != "in":
                continue

            try:
                min_num = int(''.join(filter(str.isdigit, minuto_str.split("'")[0])) or 0)
            except:
                continue

            # 5' a 30'
            if min_num < 5 or min_num > 30:
                continue

            competidores = comp.get("competitors", [])
            if len(competidores) < 2:
                continue

            casa = competidores[0]
            fora = competidores[1]
            for c in competidores:
                if c.get("homeAway") == "home":
                    casa = c
                if c.get("homeAway") == "away":
                    fora = c

            gols_casa = int(casa.get("score", 0))
            gols_fora = int(fora.get("score", 0))

            # SÓ 0-0
            if gols_casa != 0 or gols_fora != 0:
                continue

            jogos_ao_vivo += 1
            event_id = evento.get("id")
            liga_slug = evento.get("league", {}).get("slug", "soccer")

            # SÓ 1 VEZ POR JOGO
            if event_id in enviados:
                continue

            summary = buscar_estatisticas(event_id, liga_slug)
            if not summary:
                continue

            stats_casa = extrair_stats(summary, casa.get("team", {}).get("id"))
            stats_fora = extrair_stats(summary, fora.get("team", {}).get("id"))

            nome_casa = casa.get("team", {}).get("displayName", "Casa")
            nome_fora = fora.get("team", {}).get("displayName", "Fora")
            nome_liga = evento.get("league", {}).get("name", "ESPN")

            for time_nome, stats, lado in [
                (nome_casa, stats_casa, "CASA"),
                (nome_fora, stats_fora, "FORA")
            ]:
                # CRITÉRIOS FINAIS - SEM FILTRO DE LIGA
                # Posse 60%+ | Remates 5+ | Cantos 3+ | Ataques 1.5 por minuto
                ataques_necessarios = min_num * 1.5

                if stats["posse"] >= 60 and stats["remates"] >= 5 and stats["cantos"] >=
