import requests, time

TOKEN = "9162270861:AAEidtEnMCBDAn46aaQH9b3igI3Ohz0mIGY"
URL = f"https://api.telegram.org/bot{TOKEN}"
last = 0
start = time.time()

print("Бот запущен на GitHub.")

while time.time() - start < 20400:
    try:
        r = requests.get(f"{URL}/getUpdates", params={"offset": last + 1, "timeout": 30}, timeout=40).json()
        if r.get("ok"):
            for u in r.get("result", []):
                last = u["update_id"]
                m = u.get("message", {})
                cid = m.get("chat", {}).get("id")
                txt = m.get("text", "")
                if txt == "/start":
                    requests.post(f"{URL}/sendMessage", json={"chat_id": cid, "text": "Привет! Бот работает 24/7."}, timeout=15)
                elif txt == "/news":
                    n = requests.get("https://cryptocurrency.cv/api/news", timeout=10).json().get("articles", [])
                    a = "\n".join("• " + x.get("title", "") for x in n[:3]) or "Новостей нет."
                    requests.post(f"{URL}/sendMessage", json={"chat_id": cid, "text": a}, timeout=15)
    except Exception as e:
        print("Err:", e)
        time.sleep(5)
