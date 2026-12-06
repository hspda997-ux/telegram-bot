import urllib.request
import json
import time
import os
import http.server
import socketserver
import threading

# Токен будет браться из секретных настроек сервера Render
TOKEN = os.environ.get('BOT_TOKEN')

def get_updates(offset):
    url = f"https://api.telegram.org/bot{TOKEN}/getUpdates?offset={offset}&timeout=10"
    try:
        with urllib.request.urlopen(url) as response:
            return json.loads(response.read().decode('utf-8'))
    except Exception as e:
        print("Ошибка сети:", e)
        time.sleep(3)
        return None

def send_message(chat_id, text):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = json.dumps({"chat_id": chat_id, "text": text}).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
    try:
        urllib.request.urlopen(req)
    except Exception as e:
        print("Ошибка отправки:", e)

# --- Заглушка для Render (чтобы сервер не засыпал) ---
def run_dummy_server():
    port = int(os.environ.get("PORT", 8080))
    handler = http.server.SimpleHTTPRequestHandler
    with socketserver.TCPServer(("", port), handler) as httpd:
        httpd.serve_forever()

threading.Thread(target=run_dummy_server, daemon=True).start()
# ----------------------------------------------------

print("🤖 Бот запущен в облаке!")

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
                
                if text == "/start":
                    send_message(chat_id, "Привет! Я теперь работаю с сервера!")
                elif text == "привет":
                    send_message(chat_id, "И тебе привет! 🚀")
                else:
                    send_message(chat_id, "Я тебя не понимаю. Напиши 'привет'.")
