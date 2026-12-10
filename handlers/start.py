from aiogram import Router
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from services.osint import check_username

router = Router()

@router.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        f"Привет, {message.from_user.full_name}!\n"
        "Я твой личный OSINT-бот. Напиши /username <ник>, чтобы проверить, где он зарегистрирован."
    )

@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer("Команды:\n/start — приветствие\n/help — эта справка\n/username <ник> — поиск профиля")

@router.message(Command("username"))
async def cmd_username(message: Message):
    args = message.text.split(maxsplit=1)
    
    if len(args) < 2:
        await message.answer("Пожалуйста, напиши ник после команды. Например: <code>/username elonmusk</code>", parse_mode="HTML")
        return
        
    username = args[1].strip()
    
    msg = await message.answer(f"🔎 Ищу <b>{username}</b> по базам сайтов...", parse_mode="HTML")
    
    results = await check_username(username)
    
    if not results:
        await msg.edit_text(f"❌ Ничего не найдено для ника <b>{username}</b>.")
        return
        
    # --- ТУТ НАЧИНАЕТСЯ ДИЗАЙН ---
    
    # Формируем красивый текст с эмодзи
    response_text = f"👤 <b>Результаты поиска для:</b> <code>{username}</code>\n\n"
    response_text += f"✅ <b>Найдено на {len(results)} сайтах:</b>\n\n"
    
    # Создаем список кнопок для каждого сайта
    keyboard_buttons = []
    
    for site, url in results.items():
        # Добавляем в текстовый список
        response_text += f"🔹 {site}\n"
        # Создаем кнопку со ссылкой
        keyboard_buttons.append([InlineKeyboardButton(text=f"Перейти на {site}", url=url)])
        
    # Создаем саму клавиатуру
    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    
    # Отправляем сообщение с кнопками
    await msg.edit_text(
        text=response_text, 
        reply_markup=keyboard, 
        parse_mode="HTML",
        disable_web_page_preview=True
    )
