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
   
