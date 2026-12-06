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

# Твоя ссылка на картинку (жаба)
BANNER_URL = "https://github.com/hspda997-ux/telegram-bot/raw/refs/heads/main/48B1E20F-262E-4E0F-BEA2-7C89B994D726.png"

def get_updates(offset):
    url = f"https://api.telegram.org/bot{TOKEN}/getUpdates?offset={offset}&timeout=10"
    try:
        with urllib.request.urlopen(url) as response:
            return json.loads(response.read().decode('utf-8'))
    except Exception as e:
        time.sleep(3)
        return None

# Функция для текста
def send_message(chat_id, text, reply_markup=None):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    payload = {"chat_id": chat_id, "text": text}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
    try:
        urllib.request.urlopen(req)
    except Exception as e:
        print("Ошибка отправки:", e, flush=True)

# НОВАЯ Функция для отправки картинки с текстом
def send_photo(chat_id, photo_url, caption, reply_markup=None):
    url = f"https://api.telegram.org/bot{TOKEN}/sendPhoto"
    payload = {
        "chat_id": chat_id, 
        "photo": photo_url, 
        "caption": caption,
        "parse_mode": "HTML"
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
    try:
        urllib.request.urlopen(req)
    except Exception as e:
        print("Ошибка отправки фото:", e, flush=True)

def answer_callback(callback_id, text=None):
    url = f"https://api.telegram.org/bot{TOKEN}/answerCallbackQuery"
    payload = {"callback_query_id": callback_id}
    if text:
        payload["text"] = text
        payload["show_alert"] = True
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
    urllib.request.urlopen(req)

# Заглушка для Render
def run_dummy_server():
    port = int(os.environ.get("PORT", 8080))
    handler = http.server.SimpleHTTPRequestHandler
    with socketserver.TCPServer(("", port), handler) as httpd:
        httpd.serve_forever()

threading.Thread(target=run_dummy_server, daemon=True).start()
print("🎰 Казик-бот с картинкой запущен!", flush=True) 

urllib.request.urlopen(f"https://api.telegram.org/bot{TOKEN}/deleteWebhook")

last_update_id = 0

def get_main_keyboard():
    return {
        "inline_keyboard": [
            [{"text": "🎰 Играть (ставка 100)", "callback_data": "play"}],
            [{"text": "💰 Баланс", "callback_data": "balance"}]
        ]
    }

while True:
    updates = get_updates(last_update_id)
    
    if updates and updates.get("result"):
        for update in updates["result"]:
            last_update_id = update["update_id"] + 1
            
            # Обработка кнопок
            if "callback_query" in update:
                callback = update["callback_query"]
                chat_id = callback["message"]["chat"]["id"]
                data = callback["data"]
                
                if chat_id not in balances:
                    balances[chat_id] = 1000

                if data == "balance":
                    answer_callback(callback["id"], f"Твой баланс: {balances[chat_id]} монет 🪙")
                elif data == "play":
                    if balances[chat_id] >= 100:
                        balances[chat_id] -= 100
                        if random.choice([True, False]):
                            win_amount = 200
                            balances[chat_id] += win_amount
                            answer_callback(callback["id"], f"🎉 Ты выиграл {win_amount} монет!\nБаланс: {balances[chat_id]} 🪙")
                        else:
                            answer_callback(callback["id"], f"😢 Ты проиграл 100 монет.\nБаланс: {balances[chat_id]} 🪙")
                    else:
                        answer_callback(callback["id"], "❌ Недостаточно монет!")

            # Обработка текста
            if "message" in update and "text" in update["message"]:
                message = update["message"]
                chat_id = message["chat"]["id"]
                text = message["text"].lower()
                
                if chat_id not in balances:
                    balances[chat_id] = 1000

                if text == "/start":
                    welcome_text = (
                        f"🏛 <b>Добро пожаловать в Star Gift!</b>\n\n"
                        f"💵 Твой баланс: <b>{balances[chat_id]} монет</b> 🪙\n\n"
                        f"🌴 Расти в ранге, расти и бонусы. Играй и открывай новые уровни!\n\n"
                        f"🛡 <i>Единственный актуальный бот — этот.</i>"
                    )
                    send_photo(
                        chat_id, 
                        BANNER_URL, 
                        welcome_text, 
                        reply_markup=get_main_keyboard()
                    )
                else:
                    send_message(chat_id, "Используй кнопки для игры!", reply_markup=get_main_keyboard())
