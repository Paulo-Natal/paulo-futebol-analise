import os, json, requests
from datetime import datetime, timezone, timedelta

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("ID_DO_CHAT_DO_TELEGRAM")
ARQUIVO = "ja_enviados.json"

# Ligas fixas como plano B se o scorepanel falhar
LIGAS_FIXAS = [
    "eng.1","esp.1","ita.1","ger.1","fra.1","por.1","ned.1","bel.1",
    "sco.1","tur.1","gre.1","sui.1","aut.1","den.1","swe.1","nor.1",
    "pol.1","cze.1","cro.1","ukr.1","rus.1","bra.1","arg.1","chi.1",
    "mex.1","usa.1","col.1"
]

def enviar(msg):
    if not TELEGRAM_TOKEN or not CHAT_ID:
        print("Sem Telegram configurado")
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
    # 1. Tenta scorepanel - apanha tudo
    try:
        url = "https://site.api.espn.com/apis/site/v2/sports/soccer/scorepanel?lang=pt&region=pt&limit=250"
        r = requests.get(url, timeout=20)
        data = r.json()
        for sport in data.get("sports", []):
            for league in sport.get("leagues", []):
                for ev in league.get("events", []):
                    eventos.append(ev)
        print(f"Eventos via scorepanel: {len(eventos)}")
    except Exception as e:
        print("Erro scorepanel:", e)

    # 2. Plano B - ligas fixas
    if len(eventos) < 5:
        print("Scorepanel fraco, a usar ligas fixas")
        for liga in LIGAS_FIXAS:
            try:
                url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{liga}/scoreboard?lang=pt&region=pt"
                r = requests.get(url, timeout=15)
                data = r.json()
                for ev in data.get("events", []):
                    eventos.append(ev)
            except:
                pass
    print(f"Total eventos na ESPN: {len(eventos)}")
    return eventos

def esta_ao_vivo(ev):
    status = ev.get("status", {})
    state = status.get("type", {}).get("state", "")
    # Caso normal: ESPN já diz que está ao vivo
    if state == "in":
        return True
    # CORREÇÃO CHILE: ESPN ainda diz "pre" mas o jogo já começou
    # Se já passou da hora de início há menos de 2h, considera ao vivo
    try:
        data_str = ev.get("date", "")
        if data_str and state == "pre":
            inicio = datetime.fromisoformat(data_str.replace("Z", "+00:00"))
            agora = datetime.now(timezone.utc)
            diff = (agora - inicio).total_seconds() / 60
            if 0 <= diff <= 120:
                print(f"Correção: jogo {ev.get('id')} começou há {int(diff)}min mas ESPN ainda diz pre -> considerar ao vivo")
                return True
    except Exception as e:
        print("Erro ao verificar hora:", e)
    return False

def buscar_stats(event_id):
    try:
        url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/all/summary?event={event_id}"
        r = requests.get(url, timeout=20)
        data = r.json()
        # Estatísticas
        stats = {}
        for team_stats in data.get("boxScore", {}).get("teams", []):
            team_id = str(team_stats.get("team", {}).get("id"))
            d = {}
            for s in team_stats.get("statistics", []):
                d[s.get("name")] = s.get("displayValue")
            stats[team_id] = d
        return stats, data
    except Exception as e:
        print(f"Erro stats {event_id}:", e)
        return {}, None

def main():
    enviados = carregar_enviados()
    print(f"Jogos ja enviados antes: {len(enviados)}")
    eventos = buscar_eventos()

    ao_vivo = []
    for ev in eventos:
        if esta_ao_vivo(ev):
            ao_vivo.append(ev)

    print(f"Jogos ao vivo (sem filtro de liga): {len(ao_vivo)}")

    for ev in ao_vivo:
        event_id = str(ev.get("id"))
        if event_id in enviados:
            continue

        try:
            status = ev.get("status", {})
            minuto = status.get("displayClock", "0'")
            # Tira o ' da string "7'" -> 7
            minuto_num = int(''.join(filter(str.isdigit, minuto)) or 0)

            competidores = ev.get("competitions", [{}])[0].get("competitors", [])
            if len(competidores) < 2:
                continue

            casa = competidores[0]
            fora = competidores[1]
            # ESPN nem sempre põe casa primeiro, confirma pelo homeAway
            for c in competidores:
                if c.get("homeAway") == "home":
                    casa = c
                if c.get("homeAway") == "away":
                    fora = c

            placar_casa = int(casa.get("score", 0) or 0)
            placar_fora = int(fora.get("score", 0) or 0)
            nome_casa = casa.get("team", {}).get("displayName", "Casa")
            nome_fora = fora.get("team", {}).get("displayName", "Fora")
            liga_nome = ev.get("competitions", [{}])[0].get("league", {}).get("name", "Liga")

            print(f"A analisar: {nome_casa} {placar_casa}-{placar_fora} {nome_fora} | {minuto} | {liga_nome}")

            # FILTROS
            # 1. Só 0-0
            if placar_casa != 0 or placar_fora != 0:
                continue
            # 2. Só 5' a 30'
            if not (5 <= minuto_num <= 30):
                continue

            # 3. Buscar stats
            stats, detalhe = buscar_stats(event_id)
            if not stats:
                print(f"  Sem stats ainda para {nome_casa}")
                continue

            id_casa = str(casa.get("team", {}).get("id"))
            id_fora = str(fora.get("team", {}).get("id"))

            def pega(team_id, chave):
                try:
                    v = stats.get(team_id, {}).get(chave, "0")
                    return float(str(v).replace("%", "").replace(",", "."))
                except:
                    return 0

            # Testa Casa e Fora
            for lado, team_id, nome, outro_nome in [
                ("CASA", id_casa, nome_casa, nome_fora),
                ("FORA", id_fora, nome_fora, nome_casa)
            ]:
                posse = pega(team_id, "possessionPct")
                remates = pega(team_id, "totalShots")
                cantos = pega(team_id, "wonCorners")
                ataques = pega(team_id, "totalAttacks")

                ataques_por_min = ataques / minuto_num if minuto_num > 0 else 0

                print(f"  {lado} {nome}: Posse {posse}% Remates {remates} Cantos {cantos} Ataques {ataques} ({ataques_por_min:.2f}/min)")

                if posse >= 60 and remates >= 5 and cantos >= 3 and ataques_por_min >= 1.5:
                    msg = (
                        f"🔥 <b>SINAL AO VIVO - {lado}</b>\n\n"
                        f"🏆 {liga_nome}\n"
                        f"⚽ {nome_casa} 0-0 {nome_fora}\n"
                        f"⏱️ {minuto}\n\n"
                        f"📊 <b>{nome}</b> a amassar:\n"
                        f"Posse: {int(posse)}%\n"
                        f"Remates: {int(remates)}\n"
                        f"Cantos: {int(cantos)}\n"
                        f"Ataques: {int(ataques)} ({ataques_por_min:.1f}/min)\n\n"
                        f"👉 Próximo golo: {nome}"
                    )
                    enviar(msg)
                    print(f"  ✅ SINAL ENVIADO {nome}")
                    enviados.append(event_id)
                    salvar_enviados(enviados)
                    break

        except Exception as e:
            print(f"Erro no jogo {event_id}: {e}")
            continue

    salvar_enviados(enviados)
    print("Fim da ronda")

if __name__ == "__main__":
    main()
