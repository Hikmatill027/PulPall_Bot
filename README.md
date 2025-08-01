# Budget Tracker Bot 🤖💰

A professional Telegram bot for personal finance tracking with support for multiple currencies, categories, and detailed financial reports.

## Features ✨

- **Multi-currency Support**: Track expenses and income in UZS, USD, EUR, and RUB
- **Automatic Currency Conversion**: All amounts are converted to UZS for consistent reporting
- **Predefined Categories**: Comprehensive list of expense and income categories in Uzbek
- **Custom Categories**: Users can create their own categories
- **Financial Reports**: Detailed summaries with category-wise breakdowns
- **User-friendly Interface**: Intuitive commands and keyboard shortcuts
- **Data Persistence**: SQLite database with proper relationships and constraints

## Project Structure 📁

```
Budget-tracker-bot/
├── bot.py                 # Main bot application
├── config.py              # Configuration and constants
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables (create this)
├── README.md             # This file
├── database/
│   ├── __init__.py
│   ├── models.py         # SQLAlchemy models
│   ├── crud.py           # Database operations
│   └── finance_tracker.db # SQLite database
├── services/
│   ├── __init__.py
│   ├── currency_converter.py # Currency conversion service
│   └── report_generator.py   # Financial report generation
├── utils/
│   ├── __init__.py
│   └── text_formatter.py     # Text formatting utilities
└── scripts/
    ├── __init__.py
    └── init_db.py            # Database initialization script
```

## Installation & Setup 🚀

### Prerequisites

- Python 3.8+
- pip
- A Telegram bot token (get from [@BotFather](https://t.me/BotFather))

### 1. Clone the Repository

```bash
git clone <repository-url>
cd Budget-tracker-bot
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Environment Configuration

Create a `.env` file in the project root:

```env
# Telegram Bot Configuration
BOT_TOKEN=your_telegram_bot_token_here

# Database Configuration
DATABASE_URL=sqlite+aiosqlite:///database/finance_tracker.db

# Admin Configuration
ADMIN_IDS=your_telegram_user_id
```

### 4. Initialize Database

```bash
python scripts/init_db.py
```

### 5. Run the Bot

```bash
python bot.py
```

## Usage 📱

### Available Commands

- `/start` - Start the bot and see available commands
- `/expense` - Add a new expense transaction
- `/income` - Add a new income transaction
- `/summary` - View financial summary and reports
- `/cancel` - Cancel current operation

### Transaction Flow

1. Use `/expense` or `/income` to start adding a transaction
2. Enter the amount (numbers only)
3. Select currency (UZS, USD, EUR, RUB)
4. Choose a category from the predefined list
5. Add an optional description
6. Confirm the transaction

### Features in Detail

#### Multi-currency Support

- All transactions are stored with original currency and amount
- Automatic conversion to UZS using Central Bank of Uzbekistan rates
- Reports show both original and converted amounts

#### Categories

**Expense Categories:**

- Oziq-ovqat (Food)
- Transport
- Uy xarajatlari (Home expenses)
- Kommunal to'lovlar (Utilities)
- Kiyim-kechak (Clothing)
- Ko'ngilochar (Entertainment)
- Ta'lim (Education)
- Sog'liq (Health)
- Aloqa (Communication)
- Boshqa xarajat (Other expenses)

**Income Categories:**

- Maosh (Salary)
- Bonus
- Sovg'a (Gift)
- Qarz qaytarildi (Loan repayment)
- Boshqa daromad (Other income)

## Technical Architecture 🏗️

### Database Design

- **Users**: Store Telegram user information and preferences
- **Categories**: Predefined and custom categories for transactions
- **Transactions**: All financial transactions with currency conversion
- **SavingsGoals**: Future feature for goal tracking

### Key Technologies

- **aiogram 3.x**: Modern Telegram Bot API framework
- **SQLAlchemy 2.x**: Async ORM for database operations
- **aiosqlite**: Async SQLite driver
- **aiohttp**: HTTP client for currency conversion
- **python-dotenv**: Environment variable management

### Code Quality

- Type hints throughout the codebase
- Comprehensive error handling
- Proper logging configuration
- Modular architecture with separation of concerns
- Async/await patterns for better performance

## Development 🛠️

### Adding New Features

1. **New Commands**: Add handlers in `bot.py`
2. **Database Changes**: Update models in `database/models.py`
3. **New Services**: Create modules in `services/`
4. **Utilities**: Add helper functions in `utils/`

### Database Migrations

For schema changes, the current approach is to:

1. Update the models
2. Delete the existing database
3. Run `python scripts/init_db.py`

**Note**: In production, implement proper migration system.

### Testing

```bash
# Run database initialization test
python scripts/init_db.py

# Test bot functionality
python bot.py
```

## Configuration ⚙️

### Environment Variables

- `BOT_TOKEN`: Your Telegram bot token
- `DATABASE_URL`: Database connection string
- `ADMIN_IDS`: Comma-separated list of admin Telegram IDs

### Supported Currencies

- UZS (Uzbekistani Som) - Base currency
- USD (US Dollar)
- EUR (Euro)
- RUB (Russian Ruble)

### Currency Conversion

Uses Central Bank of Uzbekistan API for real-time exchange rates.

## Troubleshooting 🔧

### Common Issues

1. **Database Integrity Error**

   - Delete `database/finance_tracker.db`
   - Run `python scripts/init_db.py`

2. **Module Not Found**

   - Ensure all dependencies are installed: `pip install -r requirements.txt`

3. **Bot Token Issues**

   - Verify your bot token in `.env` file
   - Check that the bot is not already running

4. **Currency Conversion Failures**
   - Check internet connection
   - Verify CBU API availability

## Future Enhancements 🚀

- [ ] Monthly budget tracking
- [ ] Savings goals
- [ ] Export functionality (CSV, PDF)
- [ ] Charts and graphs
- [ ] Reminder notifications
- [ ] Multi-language support
- [ ] Web dashboard
- [ ] Backup and restore functionality

## Contributing 🤝

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License 📄

This project is licensed under the MIT License - see the LICENSE file for details.

## Support 💬

For support and questions:

- Create an issue in the repository
- Contact the development team

---

**Built with ❤️ for better financial management**
