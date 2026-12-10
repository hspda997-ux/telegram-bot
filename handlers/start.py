from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from services.osint import check_username, check_link, check_email, check_ip, create_username_file
from services.osint import add_user_to_db, remove_user_from_db, is_user_in_db, log_stat, get_stats
import os

router = Router()

# --- НАСТРОЙКИ ПОДПИСКИ ---
ADMIN_ID = 7912022300  # ЗАМЕНИ НА СВОЙ ID!

def is_subscribed(user_id: int) -> bool:
    if user_id == ADMIN_ID:
        return True
    return is_user_in_db(user_id)

async def send_subscription_message(message: Message):
    text = (
        "Доступ ограничен\n\n"
        "Этот бот является премиум-инструментом для OSINT-проверок.\n\n"
        "Чтобы получить полный доступ, необходимо приобрести подписку.\n\n"
        "Для покупки напишите: @specacamo"
    )
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Написать для покупки", url="https://t.me/specacamo")]
    ])
    await message.answer(text, reply_markup=keyboard)

# --- СОСТОЯНИЯ ДЛЯ ОЖИДАНИЯ ВВОДА ---
class SearchStates(StatesGroup):
    waiting_for_username = State()
    waiting_for_ip = State()
    waiting_for_email = State()
    waiting_for_link = State()

# --- ГЛАВНОЕ МЕНЮ (Кнопки внизу) ---
def get_main_keyboard():
    kb = [
        [KeyboardButton(text="🔍 Поиск по нику"), KeyboardButton(text="🌐 Поиск по IP")],
        [KeyboardButton(text="📧 Поиск по почте"), KeyboardButton(text="🔗 Проверка ссылки")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

# --- АДМИНКА ---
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
    if message.from_user.id != ADMIN_ID: return
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer("Напиши ID пользователя. Например: /adduser 123456789")
        return
    try:
        new_id = int(args[1].strip())
        add_user_to_db(new_id, "client")
        await message.answer(f"✅ Пользователь {new_id} добавлен в базу.")
    except ValueError:
        await message.answer("❌ Ошибка: ID должен состоять только из цифр.")

@router.message(Command("removeuser"))
async def cmd_removeuser(message: Message):
    if message.from_user.id != ADMIN_ID: return
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer("Напиши ID пользователя. Например: /removeuser 123456789")
        return
    try:
        new_id = int(args[1].strip())
        remove_user_from_db(new_id)
        await message.answer(f"🗑 Пользователь {new_id} удален из базы.")
    except ValueError:
        await message.answer("❌ Ошибка: ID должен состоять только из цифр.")

# --- СТАРТ И МЕНЮ ---
@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()  # Сбрасываем предыдущие состояния
    await message.answer(
        f"Привет, {message.from_user.full_name}!\n"
        "Выбери нужную функцию в меню ниже 👇",
        reply_markup=get_main_keyboard()
    )

# --- ЛОВИМ НАЖАТИЯ КНОПОК И ВКЛЮЧАЕМ ОЖИДАНИЕ ---

@router.message(F.text == "🔍 Поиск по нику")
async def btn_username(message: Message, state: FSMContext):
    if not is_subscribed(message.from_user.id):
        await send_subscription_message(message)
        return
    await message.answer("Отправь мне ник (без @). Например: elonmusk")
    await state.set_state(SearchStates.waiting_for_username)

@router.message(F.text == "🌐 Поиск по IP")
async def btn_ip(message: Message, state: FSMContext):
    if not is_subscribed(message.from_user.id):
        await send_subscription_message(message)
        return
    await message.answer("Отправь мне IP-адрес. Например: 8.8.8.8")
    await state.set_state(SearchStates.waiting_for_ip)

@router.message(F.text == "📧 Поиск по почте")
async def btn_email(message: Message, state: FSMContext):
    if not is_subscribed(message.from_user.id):
        await send_subscription_message(message)
        return
    await message.answer("Отправь мне почту. Например: test@gmail.com")
    await state.set_state(SearchStates.waiting_for_email)

@router.message(F.text == "🔗 Проверка ссылки")
async def btn_link(message: Message, state: FSMContext):
    if not is_subscribed(message.from_user.id):
        await send_subscription_message(message)
        return
    await message.answer("Отправь мне ссылку. Например: https://example.com")
    await state.set_state(SearchStates.waiting_for_link)

# --- ОБРАБОТКА ВВЕДЕННЫХ ДАННЫХ ---

@router.message(SearchStates.waiting_for_username)
async def process_username(message: Message, state: FSMContext):
    await state.clear()
    username = message.text.strip().replace("@", "")
    log_stat(message.from_user.id, "username")
    msg = await message.answer(f"🔎 Ищу {username} по базам сайтов...")
    
    results = await check_username(username)
    if not results:
        await msg.edit_text(f"❌ Ничего не найдено для ника {username}.")
        return
        
    filename = create_username_file(username, results)
    response_text = f"👤 Найдено профилей: {len(results)}\nНажми на кнопки или скачай файл."
    keyboard_buttons = []
    for site, url in results.items():
        keyboard_buttons.append([InlineKeyboardButton(text=f"Перейти на {site}", url=url)])
    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    
    await msg.edit_text(text=response_text, reply_markup=keyboard, disable_web_page_preview=True)
    file_to_send = FSInputFile(filename)
    await message.answer_document(document=file_to_send, caption=f"📁 Отчет: {username}")
    os.remove(filename)

@router.message(SearchStates.waiting_for_ip)
async def process_ip(message: Message, state: FSMContext):
    await state.clear()
    ip_address = message.text.strip()
    log_stat(message.from_user.id, "ip")
    msg = await message.answer(f"🔎 Ищу информацию об IP: {ip_address}...")
    result = await check_ip(ip_address)
    await msg.edit_text(result)

@router.message(SearchStates.waiting_for_email)
async def process_email(message: Message, state: FSMContext):
    await state.clear()
    email = message.text.strip()
    log_stat(message.from_user.id, "email")
    msg = await message.answer(f"🔎 Ищу почту {email}...")
    result = await check_email(email)
    await msg.edit_text(result)

@router.message(SearchStates.waiting_for_link)
async def process_link(message: Message, state: FSMContext):
    await state.clear()
    url = message.text.strip()
    if not url.startswith("http"):
        url = "https://" + url
    log_stat(message.from_user.id, "link")
    msg = await message.answer("🔎 Проверяю ссылку на вирусы...")
    result = await check_link(url)
    await msg.edit_text(result, disable_web_page_preview=True)
