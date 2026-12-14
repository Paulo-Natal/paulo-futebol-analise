import os
import json
import requests

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
ARQUIVO_ENVIADOS = "ja_enviados.json"

URL_SCOREBOARD = "https://site.api.espn.com/apis/site/v2/sports/soccer/scoreboard?lang=pt&limit=500"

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

def main():
    enviados = carregar_enviados()
    print(f"Jogos ja enviados antes: {len(enviados)}")

    try:
        r = requests.get(URL_SCOREBOARD, timeout=20)
        data = r.json()
    except Exception as e:
        print(f"Erro scoreboard: {e}")
        return

    jogos_ao_vivo = 0

    for evento in data.get("events", []):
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

                if stats["posse"] >= 60 and stats["remates"] >= 5 and stats["cantos"] >= 3 and stats["ataques"] >= ataques_necessarios:
                    msg = (
                        f"⚽ <b>SINAL - PRESSÃO TOTAL</b>\n\n"
                        f"🏆 {nome_liga}\n"
                        f"⚔️ {nome_casa} 0-0 {nome_fora}\n"
                        f"⏱️ {min_num}'\n\n"
                        f"🔥 <b>Time a amassar: {time_nome} ({lado})</b>\n"
                        f"📊 Posse: {stats['posse']:.0f}%\n"
                        f"🎯 Remates: {stats['remates']}\n"
                        f"🚩 Cantos: {stats['cantos']}\n"
                        f"⚡ Ataques: {stats['ataques']} (precisava {ataques_necessarios:.0f})\n\n"
                        f"👉 Próximo golo: {time_nome}"
                    )
                    print(f"SINAL: {nome_casa} vs {nome_fora} - {time_nome}")
                    enviar_telegram(msg)
                    enviados.add(event_id)
                    break

        except Exception as e:
            print(f"Erro jogo: {e}")
            continue

    print(f"Jogos ao vivo (sem filtro de liga): {jogos_ao_vivo}")
    print("Fim da ronda")
    salvar_enviados(enviados)

if __name__ == "__main__":
    main()
