import requests, time, uuid
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

TG_TOKEN = "9162270861:AAEidtEnMCBDAn46aaQH9b3igI3Ohz0mIGY"
TB_TOKEN = "t.r4f8zxQmM28zZkaKy6Q8o7GKSBqFIr7d7F3qrEmz6eoVDJL-K66phmQwFINFWMqUcwblNnZU1fSnbZQwheWPmQ"
TG_URL = f"https://api.telegram.org/bot{TG_TOKEN}"
TB_URL = "https://invest-public-api.tbank.ru/rest/tinkoff.public.invest.api.contract.v1.SandboxService"

def tb_post(method, body=None):
    r = requests.post(
        f"{TB_URL}/{method}",
        headers={"Authorization": f"Bearer {TB_TOKEN}", "Content-Type": "application/json"},
        json=body or {},
        timeout=20,
        verify=False
    )
    return r.json()

def get_account_id():
    r = tb_post("GetSandboxAccounts")
    accounts = r.get("accounts", [])
    if accounts:
        return accounts[0]["id"]
    r = tb_post("OpenSandboxAccount")
    return r.get("accountId")

def get_portfolio(acc):
    return tb_post("GetSandboxPortfolio", {"accountId": acc, "currency": "RUB"})

def buy_sber(acc):
    body = {
        "accountId": acc,
        "figi": "BBG004730N88",
        "quantity": "1",
        "direction": "ORDER_DIRECTION_BUY",
        "orderType": "ORDER_TYPE_MARKET",
        "orderId": str(uuid.uuid4())
    }
    return tb_post("PostSandboxOrder", body)

def sell_sber(acc):
    body = {
        "accountId": acc,
        "figi": "BBG004730N88",
        "quantity": "1",
        "direction": "ORDER_DIRECTION_SELL",
        "orderType": "ORDER_TYPE_MARKET",
        "orderId": str(uuid.uuid4())
    }
    return tb_post("PostSandboxOrder", body)

def get_news():
    r = requests.get("https://cryptocurrency.cv/api/news", timeout=10).json()
    arts = r.get("articles", [])[:3]
    return "\n".join("• " + a.get("title", "") for a in arts) or "Новостей нет."

def get_last_id():
    r = requests.get(f"{TG_URL}/getUpdates", params={"offset": -1, "timeout": 0}, timeout=10).json()
    if r.get("ok") and r["result"]:
        return r["result"][-1]["update_id"]
    return 0

last_id = get_last_id()
acc = get_account_id()
print("Бот запущен. Счёт песочницы:", acc)

start = time.time()
while time.time() - start < 20400:
    try:
        r = requests.get(f"{TG_URL}/getUpdates", params={"offset": last_id + 1, "timeout": 30}, timeout=40).json()
        if r.get("ok"):
            for u in r.get("result", []):
                last_id = u["update_id"]
                msg = u.get("message", {})
                cid = msg.get("chat", {}).get("id")
                txt = msg.get("text", "")

                if txt == "/start":
                    requests.post(f"{TG_URL}/sendMessage", json={"chat_id": cid, "text": "Бот работает. Команды: /news, /trade, /portfolio, /sell"}, timeout=15)

                elif txt == "/news":
                    requests.post(f"{TG_URL}/sendMessage", json={"chat_id": cid, "text": get_news()}, timeout=15)

                elif txt == "/portfolio":
                    p = get_portfolio(acc)
                    positions = p.get("positions", [])
                    if positions:
                        lines = []
                        for x in positions:
                            q = x.get("quantity", {}).get("units", "0")
                            lines.append(f"• {x.get('ticker', x.get('figi', '?'))}: {q} шт.")
                        ans = "Портфель:\n" + "\n".join(lines)
                    else:
                        ans = "Портфель пуст."
                    requests.post(f"{TG_URL}/sendMessage", json={"chat_id": cid, "text": ans}, timeout=15)

                elif txt == "/trade":
                    news = get_news().lower()
                    keywords = ["bitcoin", "биткоин", "btc", "crypto", "рост", "rally", "surge"]
                    if any(k in news for k in keywords):
                        res = buy_sber(acc)
                        if res.get("orderId"):
                            ans = "✅ Виртуально куплена 1 акция SBER."
                        else:
                            ans = f"❌ Ошибка: {res.get('message', res)}"
                    else:
                        ans = "🤔 Сигналов для покупки нет."
                    requests.post(f"{TG_URL}/sendMessage", json={"chat_id": cid, "text": ans}, timeout=15)

                elif txt == "/sell":
                    res = sell_sber(acc)
                    if res.get("orderId"):
                        ans = "✅ Виртуально продана 1 акция SBER."
                    else:
                        ans = f"❌ Ошибка: {res.get('message', res)}"
                    requests.post(f"{TG_URL}/sendMessage", json={"chat_id": cid, "text": ans}, timeout=15)
    except Exception as e:
        print("Err:", e)
        time.sleep(5)
