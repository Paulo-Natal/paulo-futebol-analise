import os
import requests
from datetime import date, timedelta

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID") or os.getenv("ID_DO_CHAT_DO_TELEGRAM")
API_KEY = os.getenv("API_FOOTBALL_KEY") or os.getenv("CHAVE_DA_API")

LIGAS = {
    "Premier League": 39,
    "La Liga": 140,
    "Serie A": 135,
    "Bundesliga": 78,
    "Ligue 1": 61,
    "Primeira Liga": 94,
    "Liga dos Campeões": 2,
    "Liga Europa": 3,
}

def enviar_telegram(mensagem):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    dados = {"chat_id": CHAT_ID, "text": mensagem, "parse_mode": "HTML"}
    r = requests.post(url, data=dados, timeout=20)
    print("Telegram:", r.status_code)

def buscar_jogos_amanha():
    amanha = (date.today() + timedelta(days=1)).strftime("%Y-%m-%d")
    jogos = []
    headers = {"x-apisports-key": API_KEY}
    for nome_liga, id_liga in LIGAS.items():
        try:
            url = "https://v3.football.api-sports.io/fixtures"
            params = {"league": id_liga, "date": amanha, "season": 2026}
            r = requests.get(url, headers=headers, params=params, timeout=20)
            dados = r.json()
            print(nome_liga, "status:", r.status_code, "jogos:", len(dados.get("response", [])), "erros:", dados.get("errors"))
            for j in dados.get("response", []):
                jogos.append({
                    "liga": nome_liga,
                    "casa": j["teams"]["home"]["name"],
                    "fora": j["teams"]["away"]["name"],
                    "hora": j["fixture"]["date"][11:16]
                })
        except Exception as erro:
            print(f"Erro {nome_liga}: {erro}")
    return jogos, amanha

def principal():
    jogos, amanha = buscar_jogos_amanha()
    if not jogos:
        enviar_telegram(f"<b>Jogos de amanhã {amanha}</b>\n\nNenhum jogo encontrado.")
        return
    mensagem = f"<b>Jogos de amanhã {amanha}</b>\n\n"
    for jogo in jogos:
        mensagem += f"⚽ <b>{jogo['casa']}</b> vs <b>{jogo['fora']}</b>\n{jogo['liga']} | {jogo['hora']}\n\n"
    mensagem += "🤖 Robô Paulo Futebol Análise - Etapa 1"
    enviar_telegram(mensagem)

if __name__ == "__main__":
    principal()
