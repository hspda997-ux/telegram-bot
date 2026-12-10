from aiogram import Router
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from services.osint import check_username, check_link, check_email, check_ip

router = Router()

# --- СИСТЕМА ПОДПИСКИ ---
# ЗАМЕНИ 123456789 НА СВОЙ ID, КОТОРЫЙ УЗНАЛ У @userinfobot!
ALLOWED_USERS = [7912022300] 

def is_subscribed(user_id: int) -> bool:
    return user_id in ALLOWED_USERS

# --- КОМАНДЫ ---

@router.message(CommandStart())
async def cmd_start(message: Message):
    # Убрали все < >, чтобы Telegram не искал теги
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
        await message.answer("🔒 Для использования бота необходимо приобрести подписку.\nНапишите: @spacecamo")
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
        
    response_text = f"👤 Результаты поиска для: {username}\n\n"
    response_text += f"✅ Найдено на {len(results)} сайтах:\n\n"
    
    keyboard_buttons = []
    for site, url in results.items():
        response_text += f"🔹 {site}\n"
        keyboard_buttons.append([InlineKeyboardButton(text=f"Перейти на {site}", url=url)])
        
    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    
    await msg.edit_text(
        text=response_text, 
        reply_markup=keyboard, 
        disable_web_page_preview=True
    )

@router.message(Command("link"))
async def cmd_link(message: Message):
    if not is_subscribed(message.from_user.id):
        await message.answer("🔒 Для использования бота необходимо приобрести подписку.\nНапишите: @spacecamo")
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
        await message.answer("🔒 Для использования бота необходимо приобрести подписку.\nНапишите: @spacecamo")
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
        await message.answer("🔒 Для использования бота необходимо приобрести подписку.\nНапишите: @spacecamo")
        return
        
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer("Напиши IP-адрес после команды. Например: /ip 8.8.8.8")
        return
        
    ip_address = args[1].strip()
    msg = await message.answer(f"🔎 Ищу информацию об IP: {ip_address}...")
    result = await check_ip(ip_address)
    # parse_mode="HTML" здесь безопасен, так как в функции check_ip мы контролируем теги
    await msg.edit_text(result, parse_mode="HTML")
