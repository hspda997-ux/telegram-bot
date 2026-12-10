import aiohttp
import asyncio
import os
import sqlite3

# --- ИНИЦИАЛИЗАЦИЯ БАЗЫ ДАННЫХ ---
DB_PATH = "database.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            added_date TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            command TEXT,
            timestamp TEXT
        )
    """)
    conn.commit()
    conn.close()

def add_user_to_db(user_id: int, username: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("INSERT OR IGNORE INTO users (user_id, username, added_date) VALUES (?, ?, datetime('now'))", (user_id, username))
    conn.commit()
    conn.close()

def remove_user_from_db(user_id: int):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

def is_user_in_db(user_id: int) -> bool:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,))
    result = cursor.fetchone()
    conn.close()
    return result is not None

def log_stat(user_id: int, command: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO stats (user_id, command, timestamp) VALUES (?, ?, datetime('now'))", (user_id, command))
    conn.commit()
    conn.close()

def get_stats() -> dict:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM stats")
    total_requests = cursor.fetchone()[0]
    conn.close()
    return {"users": total_users, "requests": total_requests}

def create_username_file(username: str, results: dict) -> str:
    filename = f"osint_{username}.txt"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(f"=== OSINT Отчет по нику: {username} ===\n\n")
        f.write(f"Найдено совпадений: {len(results)}\n\n")
        f.write("Ссылки на профили:\n")
        f.write("-" * 30 + "\n")
        for site, url in results.items():
            f.write(f"[{site}]: {url}\n")
    return filename

# --- ПРОВЕРКИ ---

SITES = {
    "GitHub": "https://github.com/{}",
    "Instagram": "https://instagram.com/{}",
    "TikTok": "https://tiktok.com/@{}",
    "Twitter (X)": "https://x.com/{}",
    "VK": "https://vk.com/{}",
    "YouTube": "https://youtube.com/@{}",
    "Steam": "https://steamcommunity.com/id/{}",
    "Reddit": "https://reddit.com/user/{}",
    "Pinterest": "https://pinterest.com/{}",
    "Twitch": "https://twitch.tv/{}"
}

async def check_username(username: str) -> dict:
    results = {}
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    async with aiohttp.ClientSession(headers=headers) as session:
        async def check_site(name, url_template):
            url = url_template.format(username)
            try:
                async with session.get(url, timeout=5, allow_redirects=True) as response:
                    if response.status == 200:
                        results[name] = url
            except Exception:
                pass

        tasks = [check_site(name, url) for name, url in SITES.items()]
        await asyncio.gather(*tasks)
    return results

async def check_link(url: str) -> str:
    api_key = os.getenv("VIRUSTOTAL_API_KEY")
    if not api_key:
        return "Ошибка: API-ключ VirusTotal не настроен на сервере."

    api_url = "https://www.virustotal.com/api/v3/urls"
    headers = {"x-apikey": api_key}
    
    async with aiohttp.ClientSession() as session:
        async with session.post(api_url, headers=headers, data={"url": url}) as response:
            if response.status != 200:
                return "Не удалось отправить ссылку на проверку."
            data = await response.json()
            analysis_id = data["data"]["id"]

        await asyncio.sleep(3)
        result_url = f"https://www.virustotal.com/api/v3/analyses/{analysis_id}"
        
        async with session.get(result_url, headers=headers) as response:
            data = await response.json()
            stats = data["data"]["attributes"]["stats"]
            malicious = stats.get("malicious", 0)
            suspicious = stats.get("suspicious", 0)
            harmless = stats.get("harmless", 0)
            
            if malicious > 0 or suspicious > 0:
                return f"ОПАСНО! Ссылку пометили как вредоносную: {malicious + suspicious} антивирусов."
            else:
                return f"Ссылка чистая. Отрицательных вердиктов нет (проверено {harmless} антивирусами)."

async def check_email(email: str) -> str:
    url = f"https://api.xposedornot.com/v1/check-email/{email}"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    if "breaches" in data and data["breaches"]:
                        breaches_list = ", ".join(data["breaches"][:5])
                        return f"Почта найдена в утечках! Сайты: {breaches_list}..."
                    else:
                        return "Хорошие новости! Эта почта не найдена в открытых базах утечек."
                else:
                    return "Не удалось проверить почту. Сервис временно недоступен."
    except Exception:
        return "Ошибка при подключении к сервису проверки почты."

async def check_ip(ip: str) -> str:
    url = f"http://ip-api.com/json/{ip}?fields=status,message,country,regionName,city,isp,org,as,query"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=10) as response:
                data = await response.json()
                if data.get("status") == "fail":
                    return f"Ошибка: {data.get('message', 'Неверный IP')}"
                
                return (
                    f"Информация об IP: {data.get('query')}\n\n"
                    f"Страна: {data.get('country')}\n"
                    f"Регион/Город: {data.get('regionName')}, {data.get('city')}\n"
                    f"Провайдер: {data.get('isp')}\n"
                    f"Организация: {data.get('org')}\n"
                    f"AS: {data.get('as')}"
                )
    except Exception:
        return "Не удалось получить данные об IP. Попробуйте позже."
