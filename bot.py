import urllib.request
import json
import time
import os
import http.server
import socketserver
import threading
import random

TOKEN = os.environ.get('BOT_TOKEN')

balances = {}

def get_updates(offset):
    # Добавляем параметр timeout=10
    url = f"https://api.telegram.org/bot{TOKEN}/getUpdates?offset={offset}&timeout=10"
    try:
        with urllib.request.urlopen(url) as response:
            return json.loads(response.read().decode('utf-8'))
    except Exception as e:
        print("Ошибка сети:", e, flush=True)
        time.sleep(3)
        return None

def send_message(chat_id, text):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = json.dumps({"chat_id": chat_id, "text": text}).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
    try:
        urllib.request.urlopen(req)
    except Exception as e:
        print("Ошибка отправки:", e, flush=True)

def run_dummy_server():
    port = int(os.environ.get("PORT", 8080))
    handler = http.server.SimpleHTTPRequestHandler
    with socketserver.TCPServer(("", port), handler) as httpd:
        httpd.serve_forever()

threading.Thread(target=run_dummy_server, daemon=True).start()

# Принудительно выводим в логи
print("🎰 Казик-бот запущен в облаке!", flush=True) 
# Удаляем старые вебхуки, чтобы они не мешали
urllib.request.urlopen(f"https://api.telegram.org/bot{TOKEN}/deleteWebhook")

last_update_id = 0

while True:
    updates = get_updates(last_update_id)
    
    if updates and updates.get("result"):
        for update in updates["result"]:
            last_update_id = update["update_id"] + 1
            
            if "message" in update and "text" in update["message"]:
                message = update["message"]
                chat_id = message["chat"]["id"]
                text = message["text"].lower()
                
                print(f"📩 Получено сообщение от {chat_id}: {text}", flush=True) # Лог входящего
                
                if chat_id not in balances:
                    balances[chat_id] = 1000

                if text == "/start":
                    send_message(chat_id, f"🎰 Добро пожаловать в Казик!\nТвой баланс: {balances[chat_id]} монет 🪙\n\nНапиши 'баланс', чтобы проверить счет.\nНапиши 'играть', чтобы сделать ставку в 100 монет.")
                elif text == "баланс" or text == "/balance":
                    send_message(chat_id, f"Твой баланс: {balances[chat_id]} монет 🪙")
                elif text == "играть" or text == "/play":
                    if balances[chat_id] >= 100:
                        balances[chat_id] -= 100
                        if random.choice([True, False]):
                            win_amount = 200
                            balances[chat_id] += win_amount
                            send_message(chat_id, f"🎉 Ты выиграл {win_amount} монет!\nТвой новый баланс: {balances[chat_id]} 🪙")
                        else:
                            send_message(chat_id, f"😢 Ты проиграл 100 монет.\nТвой баланс: {balances[chat_id]} 🪙")
                    else:
                        send_message(chat_id, "❌ У тебя недостаточно монет для ставки (нужно 100).")
                else:
                    send_message(chat_id, "Я тебя не понимаю. Напиши 'баланс' или 'играть'.")
