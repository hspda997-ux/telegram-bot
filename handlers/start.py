from aiogram import Router
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from services.osint import check_username, check_link, check_email, check_ip, create_username_file
import os

router = Router()

# --- СИСТЕМА ПОДПИСКИ ---
# ЗАМЕНИ 123456789 НА СВОЙ ID!
ALLOWED_USERS = [7912022300] 

def is_subscribed(user_id: int) -> bool:
    return user_id in ALLOWED_USERS

async def send_subscription_message(message: Message):
    text = (
        "🔒 Доступ ограничен\n\n"
        "Этот бот является премиум-инструментом для OSINT-проверок.\n\n"
        "Чтобы получить полный доступ ко всем функциям (поиск по никам, IP, ссылкам и почте), "
        "необходимо приобрести подписку.\n\n"
        "💳 Для покупки напишите: @specacamo"
    )
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💬 Написать для покупки", url="https://t.me/specacamo")]
    ])
    await message.answer(text, reply_markup=keyboard)

# --- КОМАНДЫ ---

@router.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        f"Привет, {message.from_user.full_name}!\n"
        "Я твой личный OSINT-бот.\n\n"
        "Доступные команды:\n"
        "/username ник — поиск профиля\n"
        "/link ссылка — проверка ссылки\n"
        "/email почта — поиск почты\n"
        "/ip айпи — информация об IP"
    )

@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "Команды:\n"
        "/start — приветствие\n"
        "/help — эта справка\n"
        "/username ник — поиск профиля\n"
        "/link ссылка — проверка ссылки\n"
        "/email почта — поиск почты\n"
        "/ip айпи — информация об IP"
    )

# --- ЗАЩИЩЕННЫЕ КОМАНДЫ ---

@router.message(Command("username"))
async def cmd_username(message: Message):
    if not is_subscribed(message.from_user.id):
        await send_subscription_message(message)
        return
        
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer("Пожалуйста, напиши ник после команды. Например: /username elonmusk")
        return
        
    username = args[1].strip()
    msg = await message.answer(f"🔎 Ищу {username} по базам сайтов...")
    
    results = await check_username(username)
    
    if not results:
        await msg.edit_text(f"❌ Ничего не найдено для ника {username}.")
        return
        
    # 1. Создаем файл
    filename = create_username_file(username, results)
    
    # 2. Сообщение без тегов
    response_text = f"👤 Найдено профилей: {len(results)}\n"
    response_text += "Нажми на кнопки ниже, чтобы перейти, или скачай файл с полным отчетом."
    
    keyboard_buttons = []
    for site, url in results.items():
        keyboard_buttons.append([InlineKeyboardButton(text=f"Перейти на {site}", url=url)])
        
    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    
    # 3. Отправляем сообщение с кнопками
    await msg.edit_text(text=response_text, reply_markup=keyboard, disable_web_page_preview=True)
    
    # 4. Отправляем файл
    file_to_send = FSInputFile(filename)
    await message.answer_document(
        document=file_to_send, 
        caption=f"📁 Полный отчет по нику: {username}"
    )
    
    # 5. Удаляем файл с сервера
    os.remove(filename)

@router.message(Command("link"))
async def cmd_link(message: Message):
    if not is_subscribed(message.from_user.id):
        await send_subscription_message(message)
        return
        
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer("Напиши ссылку после команды. Например: /link https://example.com")
        return
    
    url = args[1].strip()
    if not url.startswith("http"):
        url = "https://" + url
        
    msg = await message.answer("🔎 Проверяю ссылку на вирусы и фишинг...")
    result = await check_link(url)
    await msg.edit_text(result, disable_web_page_preview=True)

@router.message(Command("email"))
async def cmd_email(message: Message):
    if not is_subscribed(message.from_user.id):
        await send_subscription_message(message)
        return
        
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer("Напиши почту после команды. Например: /email test@gmail.com")
        return
        
    email = args[1].strip()
    msg = await message.answer(f"🔎 Ищу почту {email} в открытых базах утечек...")
    result = await check_email(email)
    await msg.edit_text(result)

@router.message(Command("ip"))
async def cmd_ip(message: Message):
    if not is_subscribed(message.from_user.id):
        await send_subscription_message(message)
        return
        
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer("Напиши IP-адрес после команды. Например: /ip 8.8.8.8")
        return
        
    ip_address = args[1].strip()
    msg = await message.answer(f"🔎 Ищу информацию об IP: {ip_address}...")
    result = await check_ip(ip_address)
    # Тут оставляем parse_mode="HTML", так как функция check_ip формирует безопасные теги <b> сама
    await msg.edit_text(result, parse_mode="HTML")
