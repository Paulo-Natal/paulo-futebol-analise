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
        print(r.text[:400])
        return {}
    j =
