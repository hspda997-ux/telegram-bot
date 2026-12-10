from aiogram import Router, html
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from services.osint import check_username, check_link, check_email

router = Router()

@router.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        f"Привет, {html.quote(message.from_user.full_name)}!\n"
        "Я твой личный OSINT-бот. Напиши /username <ник>, чтобы проверить, где он зарегистрирован."
    )

@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "Команды:\n"
        "/start — приветствие\n"
        "/help — эта справка\n"
        "/username <ник> — поиск профиля\n"
        "/link <ссылка> — проверка ссылки\n"
        "/email <почта> — поиск почты"
    )

@router.message(Command("username"))
async def cmd_username(message: Message):
    args = message.text.split(maxsplit=1)
    
    if len(args) < 2:
        await message.answer("Пожалуйста, напиши ник после команды. Например: <code>/username elonmusk</code>", parse_mode="HTML")
        return
        
    username = args[1].strip()
    msg = await message.answer(f"🔎 Ищу <b>{html.quote(username)}</b> по базам сайтов...", parse_mode="HTML")
    
    results = await check_username(username)
    
    if not results:
        await msg.edit_text(f"❌ Ничего не найдено для ника <b>{html.quote(username)}</b>.")
        return
        
    response_text = f"👤 <b>Результаты поиска для:</b> <code>{html.quote(username)}</code>\n\n"
    response_text += f"✅ <b>Найдено на {len(results)} сайтах:</b>\n\n"
    
    keyboard_buttons = []
    for site, url in results.items():
        response_text += f"🔹 {site}\n"
        keyboard_buttons.append([InlineKeyboardButton(text=f"Перейти на {site}", url=url)])
        
    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    
    await msg.edit_text(
        text=response_text, 
        reply_markup=keyboard, 
        parse_mode="HTML",
        disable_web_page_preview=True
    )

@router.message(Command("link"))
async def cmd_link(message: Message):
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer("Напиши ссылку после команды. Например:\n<code>/link https://example.com</code>", parse_mode="HTML")
        return
    
    url = args[1].strip()
    if not url.startswith("http"):
        url = "https://" + url
        
    msg = await message.answer("🔎 Проверяю ссылку на вирусы и фишинг...")
    result = await check_link(url)
    await msg.edit_text(result, parse_mode="HTML", disable_web_page_preview=True)

@router.message(Command("email"))
async def cmd_email(message: Message):
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer("Напиши почту после команды. Например:\n<code>/email test@gmail.com</code>", parse_mode="HTML")
        return
        
    email = args[1].strip()
    msg = await message.answer(f"🔎 Ищу почту <b>{html.quote(email)}</b> в открытых базах утечек...", parse_mode="HTML")
    result = await check_email(email)
    await msg.edit_text(result, parse_mode="HTML")
