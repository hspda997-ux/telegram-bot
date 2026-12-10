import aiohttp
import asyncio
import os

# Список популярных сайтов для проверки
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
        return "❌ Ошибка: API-ключ VirusTotal не настроен на сервере."

    api_url = "https://www.virustotal.com/api/v3/urls"
    headers = {"x-apikey": api_key}
    
    async with aiohttp.ClientSession() as session:
        async with session.post(api_url, headers=headers, data={"url": url}) as response:
            if response.status != 200:
                return "❌ Не удалось отправить ссылку на проверку."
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
                return f"⚠️ <b>ОПАСНО!</b>\nСсылку пометили как вредоносную: {malicious + suspicious} антивирусов."
            else:
                return f"✅ <b>Ссылка чистая.</b>\nОтрицательных вердиктов нет (проверено {harmless} антивирусами)."

async def check_email(email: str) -> str:
    url = f"https://api.xposedornot.com/v1/check-email/{email}"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    if "breaches" in data and data["breaches"]:
                        breaches_list = ", ".join(data["breaches"][:5])
                        return f"⚠️ <b>Почта найдена в утечках!</b>\nСайты: {breaches_list}..."
                    else:
                        return "✅ <b>Хорошие новости!</b> Эта почта не найдена в открытых базах утечек."
                else:
                    return "❌ Не удалось проверить почту. Сервис временно недоступен."
    except Exception:
        return "❌ Ошибка при подключении к сервису проверки почты."


async def check_ip(ip: str) -> str:
    url = f"http://ip-api.com/json/{ip}?fields=status,message,country,regionName,city,isp,org,as,query"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=10) as response:
                data = await response.json()
                if data.get("status") == "fail":
                    return f"❌ Ошибка: {data.get('message', 'Неверный IP')}"
                
                return (
                    f"🌐 <b>Информация об IP:</b> <code>{data.get('query')}</code>\n\n"
                    f"📍 <b>Страна:</b> {data.get('country')}\n"
                    f"🏙 <b>Регион/Город:</b> {data.get('regionName')}, {data.get('city')}\n"
                    f"🏢 <b>Провайдер:</b> {data.get('isp')}\n"
                    f"🏛 <b>Организация:</b> {data.get('org')}\n"
                    f"🔢 <b>AS:</b> {data.get('as')}"
                )
    except Exception:
        return "❌ Не удалось получить данные об IP. Попробуйте позже."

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
