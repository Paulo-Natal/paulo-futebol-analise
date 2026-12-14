import os
import json
import requests

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
ARQUIVO_ENVIADOS = "ja_enviados.json"

# Lista fixa de segurança - se o scorepanel falhar, ele usa esta
LIGAS_FIXAS = [
    "eng.1", "esp.1", "ita.1", "ger.1", "fra.1", "por.1", "ned.1", "bel.1", "sui.1", "aut.1",
    "eng.2", "esp.2", "ita.2", "ger.2", "fra.2", "por.2",
    "eng.league_cup", "esp.copa_del_rey", "ita.coppa_italia", "eng.fa_cup", "fra.coupe_de_france", "ger.dfb_pokal",
    "uefa.champions", "uefa.europa", "uefa.europa_conference",
    "bra.1", "bra.2", "arg.1", "mex.1", "usa.1", "col.1", "chi.1", "uru.1", "per.1", "ecu.1",
    "tur.1", "gre.1", "rus.1", "ukr.1", "pol.1", "cze.1", "cro.1", "srb.1", "rou.1", "hun.1",
    "sco.1", "wal.1", "irl.1", "nir.1", "den.1", "swe.1", "nor.1", "fin.1", "isl.1",
    "chn.1", "jpn.1", "kor.1", "aus.1", "ind.1", "ksa.1", "uae.1", "qat.1", "egy.1", "zaf.1",
    "mar.1", "nga.1", "gha.1", "ken.1"
]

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
        return {}

def extrair_stats(summary, team_id):
    stats = {"posse": 0, "remates": 0, "cantos": 0, "ataques": 0}
    lista = summary.get("stats", [])
    for item in lista:
        if str(item.get("team", {}).get("id")) != str(team_id):
            continue
        for s in item.get("stats", []):
            nome = s.get("name", "")
            val = s.get("value", 0)
            nome_lower = nome.lower()
            if "possession" in nome_lower:
                stats["posse"] = float(val)
            if nome == "totalShots":
                stats["remates"] = int(val)
            if nome == "wonCorners":
                stats["cantos"] = int(val)
            if "attack" in nome_lower:
                stats["ataques"] = int(val)
    return stats

def buscar_todos_eventos():
    todos = []
    try:
        r = requests.get("https://site.api.espn.com/apis/site/v2/sports/soccer/scorepanel?lang=en&limit=500", timeout=20)
        dados = r.json()
        scores = dados.get("scores", [])
        print(f"Scorepanel blocos: {len(scores)}")
        for bloco in scores:
            liga_bloco = bloco.get("league", {})
            eventos = bloco.get("events", [])
            for ev in eventos:
                if "league" not in ev:
                    ev["league"] = liga_bloco
                todos.append(ev)
    except Exception as e:
        print(f"Erro scorepanel: {e}")
    print(f"Eventos via scorepanel: {len(todos)}")
    if len(todos) > 0:
        return todos
    print("Scorepanel veio vazio, a usar lista fixa de ligas")
    for slug in LIGAS_FIXAS:
        try:
            rs = requests.get(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard?lang=en&limit=100", timeout=10)
            eventos = rs.json().get("events", [])
            for ev in eventos:
                if "league" not in ev:
                    ev["league"] = {"slug": slug, "name": slug}
                todos.append(ev)
        except:
            continue
    print(f"Eventos via lista fixa: {len(todos)}")
    return todos

def main():
    enviados = carregar_enviados()
    print(f"Jogos ja enviados antes: {len(enviados)}")
    todos_eventos = buscar_todos_eventos()
    print(f"Total eventos na ESPN: {len(todos_eventos)}")
    jogos_ao_vivo = 0
    for evento in todos_eventos:
        comp = evento.get("competitions", [{}])[0]
        status = comp.get("status", {})
        tipo = status.get("type", {}).get("state", "")
        minuto_str = status.get("displayClock", "0'")
        if tipo != "in":
            continue
        digitos = ''.join(filter(str.isdigit, minuto_str.split("'")[0]))
        if digitos == "":
            continue
        min_num = int(digitos)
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
        if gols_casa != 0 or gols_fora != 0:
            continue
        jogos_ao_vivo += 1
        event_id = evento.get("id")
        liga_slug = evento.get("league", {}).get("slug", "soccer")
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
        lista_times = [(nome_casa, stats_casa, "CASA"), (nome_fora, stats_fora, "FORA")]
        for time_nome, stats, lado in lista_times:
            ataques_necessarios = min_num * 1.5
            ok = stats["posse"] >= 60 and stats["remates"] >= 5
            ok = ok and stats["cantos"] >= 3
            ok = ok and stats["ataques"] >= ataques_necessarios
            if ok:
                msg = f"⚽ SINAL - PRESSÃO TOTAL\n\n🏆 {nome_liga}\n⚔️ {nome_casa} 0-0 {nome_fora}\n⏱️ {min_num}'\n\n🔥 Time a amassar: {time_nome} ({lado})\n📊 Posse: {stats['posse']:.0f}%\n🎯 Remates: {stats['remates']}\n🚩 Cantos: {stats['cantos']}\n⚡ Ataques: {stats['ataques']} (precisava {ataques_necessarios:.0f})\n\n👉 Próximo golo: {time_nome}"
                print(f"SINAL: {nome_casa} vs {nome_fora} - {time_nome}")
                enviar_telegram(msg)
                enviados.add(event_id)
                break
    print(f"Jogos ao vivo (sem filtro de liga): {jogos_ao_vivo}")
    print("Fim da ronda")
    salvar_enviados(enviados)

if __name__ == "__main__":
    main()
