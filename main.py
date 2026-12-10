import os
import requests
from datetime import datetime, timedelta

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

LIGAS = {
    "Premier League": "4328",
    "La Liga": "4335",
    "Serie A": "4332",
    "Bundesliga": "4331",
    "Ligue 1": "4334",
    "Primeira Liga": "4344",
    "Champions League": "4480",
    "Liga Europa": "4481",
}

def enviar_telegram(mensagem):
    if not TELEGRAM_TOKEN or not CHAT_ID:
        print(mensagem)
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    data = {"chat_id": CHAT_ID, "text": mensagem, "parse_mode": "HTML"}
    r = requests.post(url, data=data, timeout=20)
    print("Telegram:", r.status_code)

def buscar_jogos_amanha():
    amanha = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    jogos = []
    for nome_liga, id_liga in LIGAS.items():
        try:
            url = f"https://www.thesportsdb.com/api/v1/json/3/eventsnextleague.php?id={id_liga}"
            dados = requests.get(url, timeout=20).json()
            for e in dados.get("events", []) or []:
                if e.get("dateEvent", "") == amanha:
                    jogos.append({
                        "liga": nome_liga,
                        "casa": e.get("strHomeTeam"),
                        "fora": e.get("strAwayTeam"),
                        "hora": e.get("strTime", "??"),
                    })
        except Exception as erro:
            print(f"Erro {nome_liga}: {erro}")
    return jogos, amanha

def main():
    jogos, amanha = buscar_jogos_amanha()
    if not jogos:
        enviar_telegram(f"📅 <b>Jogos de amanhã {amanha}</b>\n\nNenhum jogo encontrado.")
        return
    mensagem = f"📅 <b>Jogos de amanhã - {amanha}</b>\n\n"
    for jogo in jogos[:20]:
        mensagem += f"⚽ <b>{jogo['casa']} vs {jogo['fora']}</b>\n🏆 {jogo['liga']} | 🕐 {jogo['hora']}\n\n"
    mensagem += "🤖 Robô Paulo Futebol Análise - Etapa 1"
    enviar_telegram(mensagem)

if __name__ == "__main__":
    main()
