# config.py
from dotenv import load_dotenv
import os

# Load environment variables from .env file
load_dotenv()

# Bot token from environment variables
BOT_TOKEN = os.getenv("BOT_TOKEN")

# Database URL
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///database/finance_tracker.db")

# Supported currencies for transactions
SUPPORTED_CURRENCIES = ["UZS", "USD", "EUR", "RUB"]

# Predefined categories for MVP (in Uzbek)
# Format: {"type": "expense/income", "name_uz": "Category Name"}
PREDEFINED_CATEGORIES = [
    # Expenses
    {"type": "expense", "name_uz": "Oziq-ovqat"},
    {"type": "expense", "name_uz": "Transport"},
    {"type": "expense", "name_uz": "Uy xarajatlari"},
    {"type": "expense", "name_uz": "Kommunal to'lovlar"},
    {"type": "expense", "name_uz": "Kiyim-kechak"},
    {"type": "expense", "name_uz": "Ko'ngilochar"},
    {"type": "expense", "name_uz": "Ta'lim"},
    {"type": "expense", "name_uz": "Sog'liq"},
    {"type": "expense", "name_uz": "Aloqa"},
    {"type": "expense", "name_uz": "Boshqa xarajat"},

    # Income
    {"type": "income", "name_uz": "Maosh"},
    {"type": "income", "name_uz": "Bonus"},
    {"type": "income", "name_uz": "Sovg'a"},
    {"type": "income", "name_uz": "Qarz qaytarildi"},
    {"type": "income", "name_uz": "Boshqa daromad"},
]

# Base currency for all internal calculations
BASE_CURRENCY = "UZS"

# CBU API endpoint for daily exchange rates
CBU_API_URL = "https://cbu.uz/uz/arkhiv-kursov-valyut/json/"

# Default reminder time if not set by user
DEFAULT_REMINDER_TIME = "19:00" # 7 PM

# Admin Telegram IDs (for future admin features, like error reporting to you)
ADMIN_IDS = [934054673] # Replace with your Telegram User ID (integer)