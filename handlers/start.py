from aiogram import Router
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from services.osint import check_username, check_link, check_email, check_ip, create_username_file
from services.osint import add_user_to_db, remove_user_from_db, is_user_in_db, log_stat, get_stats
import os

router = Router()

# --- СИСТЕМА ПОДПИСКИ ---
# ЗАМЕНИ 123456789 НА СВОЙ ID! (узнать можно у @userinfobot)
ADMIN_ID = 7912022300

def is_subscribed(user_id: int) -> bool:
    if user_id == ADMIN_ID:
        return True
    return is_user_in_db(user_id)

async def send_subscription_message(message: Message):
    text = (
        "Доступ ограничен\n\n"
        "Этот бот является премиум-инструментом для OSINT-проверок.\n\n"
        "Чтобы получить полный доступ ко всем функциям (поиск по никам, IP, ссылкам и почте), "
        "необходимо приобрести подписку.\n\n"
        "Для покупки напишите: @specacamo"
    )
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Написать для покупки", url="https://t.me/specacamo")]
    ])
    await message.answer(text, reply_markup=keyboard)

# --- АДМИНСКИЕ КОМАНДЫ ---

@router.message(Command("stats"))
async def cmd_stats(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("У вас нет прав для этой команды.")
        return
    stats = get_stats()
    await message.answer(
        f"Статистика бота:\n\n"
        f"Пользователей с подпиской: {stats['users']}\n"
        f"Всего запросов: {stats['requests']}"
    )

@router.message(Command("adduser"))
async def cmd_adduser(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("У вас нет прав для этой команды.")
        return
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer("Напиши ID пользователя. Например: /adduser 123456789")
        return
    try:
        new_id = int(args[1].strip())
        add_user_to_db(new_id, "client")
        await message.answer(f"Пользователь {new_id} добавлен в базу. Теперь у него есть доступ!")
    except ValueError:
        await message.answer("Ошибка: ID должен состоять только из цифр.")

@router.message(Command("removeuser"))
async def cmd_removeuser(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("У вас нет прав для этой команды.")
        return
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer("Напиши ID пользователя. Например: /removeuser 123456789")
        return
    try:
        new_id = int(args[1].strip())
        remove_user_from_db(new_id)
        await message.answer(f"Пользователь {new_id} удален из базы. Доступ закрыт.")
    except ValueError:
        await message.answer("Ошибка: ID должен состоять только из цифр.")

# --- ОБЩИЕ КОМАНДЫ ---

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
    log_stat(message.from_user.id, "username")
    msg = await message.answer(f"Ищу {username} по базам сайтов...")
    
    results = await check_username(username)
    
    if not results:
        await msg.edit_text(f"Ничего не найдено для ника {username}.")
        return
        
    filename = create_username_file(username, results)
    
    response_text = f"Найдено профилей: {len(results)}\n"
    response_text += "Нажми на кнопки ниже, чтобы перейти, или скачай файл с полным отчетом."
    
    keyboard_buttons = []
    for site, url in results.items():
        keyboard_buttons.append([InlineKeyboardButton(text=f"Перейти на {site}", url=url)])
        
    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    
    await msg.edit_text(text=response_text, reply_markup=keyboard, disable_web_page_preview=True)
    
    file_to_send = FSInputFile(filename)
    await message.answer_document(
        document=file_to_send, 
        caption=f"Полный отчет по нику: {username}"
    )
    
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
        
    log_stat(message.from_user.id, "link")
    msg = await message.answer("Проверяю ссылку на вирусы и фишинг...")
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
    log_stat(message.from_user.id, "email")
    msg = await message.answer(f"Ищу почту {email} в открытых базах утечек...")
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
    log_stat(message.from_user.id, "ip")
    msg = await message.answer(f"Ищу информацию об IP: {ip_address}...")
    result = await check_ip(ip_address)
    await msg.edit_text(result)
