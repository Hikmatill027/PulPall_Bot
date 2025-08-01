import os
import sys
import asyncio
import logging
import math
import random
from typing import Dict, Any, Optional
from datetime import datetime, timedelta

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__)))
sys.path.append(PROJECT_ROOT)

from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove,
    InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
)
from aiogram.client.default import DefaultBotProperties

# Import your custom modules
from config import BOT_TOKEN, SUPPORTED_CURRENCIES, PREDEFINED_CATEGORIES, ADMIN_IDS
from database.crud import init_db, add_transaction, get_recent_transactions, get_monthly_summary_by_currency, count_transactions, check_for_daily_transactions, get_all_users
from utils.text_formatter import format_currency, escape_markdown_v2

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Initialize bot and dispatcher
bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

# Routers
main_menu_router = Router(name="main_menu_router")
fsm_router = Router(name="fsm_router")

# Constants for pagination
TRANSACTIONS_PER_PAGE = 5

MONTH_NAMES = {
    1: 'Yanvar', 2: 'Fevral', 3: 'Mart', 4: 'Aprel',
    5: 'May', 6: 'Iyun', 7: 'Iyul', 8: 'Avgust',
    9: 'Sentabr', 10: 'Oktabr', 11: 'Noyabr', 12: 'Dekabr'
}

# --- Motivational Quotes in Uzbek ---
MOTIVATIONAL_QUOTES = [
    "“Har bir katta sarmoyaning asosi kichik tejab qolingan pullardir.” - Benjamin Franklin",
    "“Moliyaviy erkinlikka erishishning eng yaxshi yo'li - sarflashdan ko'proq tejashdir.” - Robert Kiyosaki",
    "“Pul topish bu san’at, uni tejash esa buyuk san’atdir.” - Aleksandr Dyuma",
    "“Tejamkorlik oddiy odamning katta yutuqlaridir.” - Oliver Vendi Xolms",
    "“Kelajakni yaxshilash uchun bugungi sarf-xarajatlaringizni nazorat qiling.”",
    "“Moliyaviy tartib intizomdan boshlanadi.”"
]

TRANSACTION_TYPE_MAP = {
    "expense": "Xarajat",
    "income": "Daromad"
}

# --- Startup and Shutdown Handlers ---
async def on_startup(dispatcher: Dispatcher, bot: Bot):
    logger.info("Bot starting up...")
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN is not set in environment variables! Please set it in .env file.")
        sys.exit(1) # Exit if token is not set

    # Initialize database
    await init_db()
    logger.info("Database initialized and categories populated.")

    logger.info("Bot has started!")
    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(admin_id, "Bot started successfully!")
        except Exception as e:
            logger.error(f"Failed to send startup message to admin {admin_id}: {e}")


async def on_shutdown(dispatcher: Dispatcher, bot: Bot):
    logger.info("Bot shutting down...")
    await bot.session.close() # Close aiohttp session for the bot
    logger.info("Bot has shut down.")
    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(admin_id, "Bot has shut down.")
        except Exception as e:
            logger.warning(f"Failed to send shutdown message to admin {admin_id}: {e}")
            
#  Daily Reminder Logic and Scheduler ---
async def send_daily_reminder(bot: Bot, user_id: int):
    """Sends a reminder to a user if they have not recorded any transactions today."""
    try:
        has_transactions = await check_for_daily_transactions(user_id)
        if not has_transactions:
            quote = random.choice(MOTIVATIONAL_QUOTES)
            reminder_text = (
                "🗓 *Bugun hali hech qanday tranzaksiya kiritmadingiz*\n\n"
                "Sarflaringizni kuzatib boring, moliyaviy maqsadlaringizga osonroq erishasiz.\n\n"
                f"_{quote}_"
            )
            await bot.send_message(user_id, reminder_text, parse_mode=ParseMode.MARKDOWN_V2)
            logger.info(f"Daily reminder sent to user {user_id}")
    except Exception as e:
        logger.error(f"Failed to send reminder to user {user_id}: {e}")


async def daily_reminder_scheduler(bot: Bot):
    """Schedules the daily reminder to be sent at 9 PM."""
    while True:
        # Get the time for the next reminder (today at 9 PM)
        now = datetime.now()
        remind_time = now.replace(hour=21, minute=0, second=0, microsecond=0)

        # If it's already past 9 PM, schedule for tomorrow
        if now >= remind_time:
            remind_time += timedelta(days=1)
        
        # Calculate time to sleep
        sleep_duration = (remind_time - now).total_seconds()
        logger.info(f"Next reminder scheduled for {remind_time}. Sleeping for {sleep_duration:.2f} seconds.")
        await asyncio.sleep(sleep_duration)

        # Time to send the reminders
        logger.info("Sending daily reminders...")
        users = await get_all_users()
        for user_id in users:
            await send_daily_reminder(bot, user_id)

# Main menu keyboard
def get_main_menu_keyboard():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Xarajat"), KeyboardButton(text="Daromad")],
            [KeyboardButton(text="Hisobot"), KeyboardButton(text="Oxirgi tranzaksiyalar")],
            [KeyboardButton(text="Bekor qilish")]
        ],
        resize_keyboard=True # Makes the keyboard smaller/resizes to fit screen
    )
    return keyboard


# --- FSM States for Adding Transactions ---
class AddTransactionStates(StatesGroup):
    choosing_type = State()
    entering_amount = State()
    choosing_currency = State()
    choosing_category = State()
    entering_description = State()

# --- Helper functions for keyboards ---
def get_currency_keyboard():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=currency) for currency in SUPPORTED_CURRENCIES],
            [KeyboardButton(text="❌ Bekor qilish")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    return keyboard

def get_category_keyboard(transaction_type: str):
    categories = [cat["name_uz"] for cat in PREDEFINED_CATEGORIES if cat["type"] == transaction_type]
    keyboard_rows = []
    for i in range(0, len(categories), 2): # Arrange in 2 columns
        row = [KeyboardButton(text=categories[i])]
        if i + 1 < len(categories):
            row.append(KeyboardButton(text=categories[i+1]))
        keyboard_rows.append(row)
    keyboard_rows.append([KeyboardButton(text="❌ Bekor qilish")]) # Add cancel button
    return ReplyKeyboardMarkup(keyboard=keyboard_rows, resize_keyboard=True, one_time_keyboard=True)

# Helper function to generate the history message text
def generate_history_message(transactions: list, page: int, total_pages: int) -> str:
    if not transactions:
        return "🗓 Hozircha hech qanday tranzaksiyalar yo'q."

    history_text = f"🗓 *Oxirgi tranzaksiyalar {escape_markdown_v2('(')}{page}/{total_pages} sahifa{escape_markdown_v2(')')}:*\n\n"
    for i, trans_data in enumerate(transactions):
        # Escape the period after the transaction number
        escaped_number = escape_markdown_v2(str(i+1 + (page-1)*TRANSACTIONS_PER_PAGE) + '.')
        
        # Escape the date string, which contains dashes
        date_str = escape_markdown_v2(trans_data['transaction_date'].strftime('%Y-%m-%d %H:%M'))
        
        description_escaped = escape_markdown_v2(trans_data['description']) if trans_data['description'] else "Izohsiz"
        
        # The separator should be a line break
        separator = escape_markdown_v2('-' * 20)

        history_text += (
            # Escape the pipe character
            f"*{escaped_number} {date_str}* {escape_markdown_v2('|')} _{'Daromad' if trans_data['type'] == 'income' else 'Xarajat'}_\n"
            f"  Miqdor: {escape_markdown_v2(format_currency(trans_data['amount'], trans_data['currency']))}\n"
            f"  Kategoriya: {escape_markdown_v2(trans_data['category_name'])}\n"
            f"  Izoh: {description_escaped}\n"
            f"{separator}\n" 
        )
    return history_text


def get_pagination_keyboard(current_page: int, total_pages: int) -> InlineKeyboardMarkup:
    buttons = []
    if current_page > 1:
        buttons.append(InlineKeyboardButton(text="⬅️ Oldingi", callback_data=f"history_page_{current_page-1}"))
    if current_page < total_pages:
        buttons.append(InlineKeyboardButton(text="Keyingi ➡️", callback_data=f"history_page_{current_page+1}"))
    
    return InlineKeyboardMarkup(inline_keyboard=[buttons])


# --- Handlers ---

@main_menu_router.message(CommandStart())
async def command_start_handler(message: Message) -> None:
    user_name = message.from_user.full_name or "Aziz foydalanuvchi"
    welcome_text = (
        f"Assalomu alaykum, {user_name}! 👋\n\n"
        "Bu bot sizga shaxsiy moliyangizni kuzatishda yordam beradi.\n"
        "Keling, moliyangizni nazorat qilishni boshlaylik! 📈\n\n"
        "Quyidagi buyruqlardan foydalanishingiz mumkin:\n"
    )
    await message.answer(welcome_text, reply_markup=get_main_menu_keyboard())

@main_menu_router.message(Command("cancel"))
@main_menu_router.message(F.text.casefold().in_({"bekor qilish", "cancel", "❌ bekor qilish"}))
async def cancel_handler(message: Message, state: FSMContext) -> None:
    """
    Allow user to cancel any action initiated by a command (like /expense or /income).
    """
    current_state = await state.get_state()
    if current_state is None:
        await message.answer(
            "Hech qanday aktiv jarayon yo'q.",
            reply_markup=get_main_menu_keyboard()
        )
        return

    logger.info("Cancelling state %r for user %s", current_state, message.from_user.id)
    await state.clear()
    await message.answer(
        "Amal bekor qilindi.",
        reply_markup=get_main_menu_keyboard()
    )


# --- Transaction recording flow (FSM) ---
@main_menu_router.message(Command("expense"))
@main_menu_router.message(F.text.casefold() == "xarajat")
async def cmd_add_expense(message: Message, state: FSMContext):
    await state.set_state(AddTransactionStates.entering_amount)
    await state.update_data(transaction_type="expense")
    await message.answer(
        "💰 Xarajat miqdorini kiriting (faqat raqam):",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="❌ Bekor qilish")]],
            resize_keyboard=True,
            one_time_keyboard=True
        )
    )

@main_menu_router.message(Command("income"))
@main_menu_router.message(F.text.casefold() == "daromad")
async def cmd_add_income(message: Message, state: FSMContext):
    await state.set_state(AddTransactionStates.entering_amount)
    await state.update_data(transaction_type="income")
    await message.answer(
        "💵 Daromad miqdorini kiriting (faqat raqam):",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="❌ Bekor qilish")]],
            resize_keyboard=True,
            one_time_keyboard=True
        )
    )

@fsm_router.message(AddTransactionStates.entering_amount)
async def process_amount(message: Message, state: FSMContext):
    # Check for cancel first
    if message.text.casefold() == "bekor qilish":
        await state.clear()
        await message.answer(
            "Amal bekor qilindi.",
            reply_markup=get_main_menu_keyboard()
        )
        return
    
    try:
        amount = float(message.text.replace(',', '.')) # Handle comma as decimal separator
        if amount <= 0:
            await message.answer("Miqdor musbat son bo'lishi kerak. Iltimos, qayta kiriting:")
            return
        await state.update_data(amount=amount)
        await state.set_state(AddTransactionStates.choosing_currency)
        await message.answer("Valyutani tanlang:", reply_markup=get_currency_keyboard())
    except ValueError:
        await message.answer("Noto'g'ri miqdor. Iltimos, faqat raqam kiriting:")

@fsm_router.message(AddTransactionStates.choosing_currency)
async def process_currency(message: Message, state: FSMContext):
    # Check for cancel first
    if message.text.casefold() == "bekor qilish":
        await state.clear()
        await message.answer(
            "Amal bekor qilindi.",
            reply_markup=get_main_menu_keyboard()
        )
        return
    
    currency = message.text.upper()
    if currency not in SUPPORTED_CURRENCIES:
        await message.answer("Noto'g'ri valyuta. Iltimos, ro'yxatdan tanlang:",
                             reply_markup=get_currency_keyboard())
        return

    data = await state.get_data()
    transaction_type = data.get("transaction_type")

    await state.update_data(currency=currency)
    await state.set_state(AddTransactionStates.choosing_category)
    await message.answer(
        "Kategoriyani tanlang:",
        reply_markup=get_category_keyboard(transaction_type)
    )

@fsm_router.message(AddTransactionStates.choosing_category)
async def process_category(message: Message, state: FSMContext):
    # Check for cancel first
    if message.text.casefold() == "bekor qilish":
        await state.clear()
        await message.answer(
            "Amal bekor qilindi.",
            reply_markup=get_main_menu_keyboard()
        )
        return
    
    category_name = message.text
    data = await state.get_data()
    transaction_type = data.get("transaction_type")

    valid_categories = [cat["name_uz"] for cat in PREDEFINED_CATEGORIES if cat["type"] == transaction_type]

    if category_name not in valid_categories:
        await message.answer(
            "Noto'g'ri kategoriya. Iltimos, ro'yxatdan tanlang:",
            reply_markup=get_category_keyboard(transaction_type)
        )
        return

    await state.update_data(category=category_name)
    await state.set_state(AddTransactionStates.entering_description)
    await message.answer(
        "Izoh kiriting (ixtiyoriy, qisqa matn):",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="❌ Bekor qilish")]],
            resize_keyboard=True,
            one_time_keyboard=True
        )
    )

@fsm_router.message(AddTransactionStates.entering_description)
async def process_description(message: Message, state: FSMContext):
    # Check for cancel first
    if message.text.casefold() == "bekor qilish":
        await state.clear()
        await message.answer(
            "Amal bekor qilindi.",
            reply_markup=get_main_menu_keyboard()
        )
        return
    
    description = message.text.strip()
    if len(description) > 255: # Limit description length
        await message.answer("Izoh juda uzun (maksimal 255 belgi). Iltimos, qisqartiring:")
        return

    await state.update_data(description=description if description else None)
    data = await state.get_data()

    # Add transaction to database
    try:
        await add_transaction(
            user_id=message.from_user.id,
            amount=data['amount'],
            currency=data['currency'],
            transaction_type=data['transaction_type'],
            category=data['category'],
            description=data['description']
        )
        
        # Format the amount for display
        display_amount = escape_markdown_v2(format_currency(data['amount'], data['currency']))

        # Escape the category and description for MarkdownV2
        escaped_category = escape_markdown_v2(data['category'])
        escaped_description = escape_markdown_v2(data['description'] if data['description'] else 'Mavjud emas')
        transaction_type_uz = TRANSACTION_TYPE_MAP.get(data['transaction_type'], "Noma'lum")
        
        confirmation_message = (
            f"✅ *{transaction_type_uz}* muvaffaqiyatli qo'shildi\\!\n\n"
            f"Miqdor: {display_amount}\n"
            f"Kategoriya: {escaped_category}\n"
            f"Izoh: {escaped_description}"
        )
        await message.answer(confirmation_message, reply_markup=ReplyKeyboardRemove(), parse_mode=ParseMode.MARKDOWN_V2)
        logger.info(f"Transaction added: {data}")
        
        # Show main menu after successful transaction
        await message.answer(
            "Boshqa amal bajarish uchun quyidagi tugmalardan foydalaning:",
            reply_markup=get_main_menu_keyboard()
        )

    except Exception as e:
        logger.error(f"Error adding transaction for user {message.from_user.id}: {e}", exc_info=True)
        await message.answer(
            "Xatolik yuz berdi. Tranzaksiyani saqlashda muammo yuzaga keldi. Iltimos, keyinroq urinib ko'ring.",
            reply_markup=get_main_menu_keyboard()
        )
    finally:
        await state.clear() # Clear state regardless of success/failure

# Recent transactions handler
@main_menu_router.message(Command("history"))
@main_menu_router.message(F.text.casefold() == "oxirgi tranzaksiyalar")
async def cmd_history(message: Message):
    user_id = message.from_user.id
    
    try:
        total_transactions = await count_transactions(user_id)
        if total_transactions == 0:
            await message.answer("🗓 Hozircha hech qanday tranzaksiyalar yo'q.", reply_markup=get_main_menu_keyboard())
            return
        
        total_pages = math.ceil(total_transactions / TRANSACTIONS_PER_PAGE)
        
        transactions = await get_recent_transactions(user_id, limit=TRANSACTIONS_PER_PAGE, offset=0)
        
        history_text = generate_history_message(transactions, 1, total_pages)

        await message.answer(
            history_text, 
            parse_mode=ParseMode.MARKDOWN_V2, 
            reply_markup=get_pagination_keyboard(1, total_pages)
        )
        
    except Exception as e:
        logger.error(f"Error fetching history for user {user_id}: {e}")
        await message.answer(
            "❌ Tranzaksiyalar tarixini olishda xatolik yuz berdi. Iltimos, keyinroq qayta urinib ko'ring.",
            reply_markup=get_main_menu_keyboard()
        )

# Callback handler for pagination buttons
@dp.callback_query(F.data.startswith("history_page_"))
async def history_callback_handler(callback_query: CallbackQuery):
    user_id = callback_query.from_user.id
    
    # Get the page number from the callback data
    page = int(callback_query.data.split('_')[-1])
    offset = (page - 1) * TRANSACTIONS_PER_PAGE
    
    try:
        total_transactions = await count_transactions(user_id)
        total_pages = math.ceil(total_transactions / TRANSACTIONS_PER_PAGE)
        
        if page > total_pages or page < 1:
            await callback_query.answer("Sahifa mavjud emas.", show_alert=True)
            return

        transactions = await get_recent_transactions(user_id, limit=TRANSACTIONS_PER_PAGE, offset=offset)
        
        history_text = generate_history_message(transactions, page, total_pages)
        reply_markup = get_pagination_keyboard(page, total_pages)
        
        await callback_query.message.edit_text(
            history_text,
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=reply_markup
        )
        await callback_query.answer()
    
    except Exception as e:
        logger.error(f"Error processing history pagination for user {user_id}: {e}")
        await callback_query.message.answer(
            "❌ Tranzaksiyalar tarixini yangilashda xatolik yuz berdi. Iltimos, qayta urinib ko'ring.",
            reply_markup=get_main_menu_keyboard()
        )


# --- Summary Handler ---
@main_menu_router.message(Command("summary"))
@main_menu_router.message(F.text.casefold() == "hisobot")
async def cmd_summary(message: Message):
    user_id = message.from_user.id
    current_date = datetime.now()
    
    try:    
        monthly_summary = await get_monthly_summary_by_currency(user_id, current_date.year, current_date.month)
        month_name = MONTH_NAMES.get(current_date.month, "Noma'lum")
        
        if not monthly_summary:
            await message.answer(f"📊 Hozircha {month_name} oyi uchun hech qanday tranzaksiyalar yo'q.")
            return

        summary_text = f"📊 *{current_date.year} yil {month_name} oyi uchun hisobot*:\n\n"
        
        for currency, totals in monthly_summary.items():
            income = totals['income']
            expense = totals['expense']
            balance = totals['balance']

            income_str = escape_markdown_v2(format_currency(income, currency))
            expense_str = escape_markdown_v2(format_currency(expense, currency))
            balance_str = escape_markdown_v2(format_currency(balance, currency))

            # Corrected line: escape the separator
            separator = escape_markdown_v2("---")
            
            summary_text += (
                f"{separator} {currency} {separator}\n"
                f"📥 Jami Daromad: {income_str}\n"
                f"📤 Jami Xarajat: {expense_str}\n"
                f"💰 Balans: {balance_str}\n\n"
            )

        await message.answer(summary_text, parse_mode=ParseMode.MARKDOWN_V2, reply_markup=get_main_menu_keyboard())
        
    except Exception as e:
        logger.error(f"Error generating summary for user {user_id}: {e}")
        await message.answer(
            "❌ Hisobot yaratishda xatolik yuz berdi. Iltimos, keyinroq qayta urinib ko'ring.",
            reply_markup=get_main_menu_keyboard()
        )


# --- Register router and start polling ---
async def main():
    dp.include_router(main_menu_router)
    dp.include_router(fsm_router)
    
    # Register startup/shutdown handlers
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    # Start polling
    logger.info("Starting polling...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user (KeyboardInterrupt).")
    except Exception as e:
        logger.error(f"An unhandled error occurred: {e}", exc_info=True)