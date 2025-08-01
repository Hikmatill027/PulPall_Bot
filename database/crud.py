from datetime import date, datetime
from typing import List, Optional, Tuple, Dict
from sqlalchemy import select, func, desc, extract
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.sql.expression import case
import logging
from config import DATABASE_URL, PREDEFINED_CATEGORIES
from database.models import Base, User, Category, Transaction

# Setup the asynchronous database engine and session factory
engine = create_async_engine(DATABASE_URL, echo=False) # Set echo=True for SQL logging (useful for debugging)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)
logger = logging.getLogger(__name__)

async def init_db():
    """Initializes the database: creates tables and populates predefined categories."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await populate_predefined_categories()

async def populate_predefined_categories():
    async with AsyncSessionLocal() as session:
        # Check if ANY predefined categories exist to avoid unnecessary checks for all
        # This speeds up subsequent runs and helps ensure atomicity.
        existing_predefined_count = await session.scalar(
            select(func.count(Category.id)).where(Category.is_predefined == True)
        )

        if existing_predefined_count > 0:
            logger.info("Predefined categories already exist. Skipping population.")
            return # Exit if categories are already there

        logger.info("Populating predefined categories...")
        for cat_data in PREDEFINED_CATEGORIES:
            # We already checked above, but as a double-check inside loop, for safety
            # (though the 'if existing_predefined_count > 0' check makes this less likely to hit)
            existing_category = await session.scalar(
                select(Category).where(
                    Category.name_uz == cat_data["name_uz"],
                    Category.is_predefined == True
                )
            )
            if not existing_category:
                new_category = Category(
                    name_uz=cat_data["name_uz"],
                    type=cat_data["type"],
                    is_predefined=True,
                    user_id=None
                )
                session.add(new_category)
                logger.info(f"Added predefined category: {cat_data['name_uz']}")
            else:
                logger.debug(f"Predefined category already exists: {cat_data['name_uz']}")
        
        try:
            await session.commit()
            logger.info("Predefined categories population complete.")
        except Exception as e:
            await session.rollback() # Rollback in case of error
            logger.error(f"Error during predefined categories population: {e}", exc_info=True)
            # Re-raise the exception if you want it to propagate, or just log
            raise # Re-raise to signal a problem during DB setup


# --- User Operations ---
async def get_or_create_user(
    telegram_id: int,
    username: Optional[str] = None,
    first_name: Optional[str] = None,
    last_name: Optional[str] = None,
    language_code: str = 'uz'
) -> User:
    """Retrieves an existing user or creates a new one."""
    async with AsyncSessionLocal() as session:
        user = await session.get(User, telegram_id)
        if not user:
            user = User(
                id=telegram_id,
                username=username,
                first_name=first_name,
                last_name=last_name,
                language_code=language_code
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)
        return user

async def get_user(telegram_id: int) -> Optional[User]:
    """Retrieves a user by their Telegram ID."""
    async with AsyncSessionLocal() as session:
        return await session.get(User, telegram_id)

async def update_user_reminder_time(user_id: int, reminder_time: str, enabled: bool) -> Optional[User]:
    """Updates a user's reminder settings."""
    async with AsyncSessionLocal() as session:
        user = await session.get(User, user_id)
        if user:
            user.reminder_time = reminder_time
            user.reminder_enabled = enabled
            await session.commit()
            await session.refresh(user)
        return user

# --- Category Operations ---
async def get_categories_by_type(category_type: str, user_id: int) -> List[Category]:
    """
    Retrieves predefined and user-defined categories for a given type and user.
    User-defined categories will always be visible to the user who created them.
    Predefined categories are visible to all users.
    """
    async with AsyncSessionLocal() as session:
        stmt = select(Category).where(
            Category.type == category_type,
            (Category.is_predefined == True) | (Category.user_id == user_id)
        ).order_by(Category.name_uz)
        result = await session.execute(stmt)
        return result.scalars().all()

async def get_category_by_name_and_user(name: str, user_id: int, category_type: str) -> Optional[Category]:
    """Retrieves a category by name, considering both predefined and user-specific."""
    async with AsyncSessionLocal() as session:
        stmt = select(Category).where(
            Category.name_uz == name,
            Category.type == category_type,
            (Category.is_predefined == True) | (Category.user_id == user_id)
        )
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

async def create_category(user_id: int, name_uz: str, category_type: str) -> Category:
    """Creates a new user-defined category."""
    async with AsyncSessionLocal() as session:
        new_category = Category(
            name_uz=name_uz,
            type=category_type,
            is_predefined=False,
            user_id=user_id
        )
        session.add(new_category)
        await session.commit()
        await session.refresh(new_category)
        return new_category

# --- Transaction Operations ---
async def add_transaction(
    user_id: int,
    amount: float, # Original amount
    currency: str, # Original currency
    transaction_type: str,
    category: str,
    description: Optional[str] = None,
    transaction_date: Optional[date] = None
) -> Transaction:
    """Adds a new expense or income transaction."""
    async with AsyncSessionLocal() as session:
        # Get or create the category
        category_obj = await get_category_by_name_and_user(category, user_id, transaction_type)
        # Note: We are keeping the logic to create a new category if it doesn't exist
        # as a fallback, even if we are not explicitly using user-defined categories
        # in the MVP. We can remove this if you want to strictly enforce predefined
        # categories for the initial version.
        if not category_obj:
            category_obj = await create_category(user_id, category, transaction_type)
        
        transaction = Transaction(
            user_id=user_id,
            type=transaction_type,
            amount=amount,
            currency=currency,
            category_id=category_obj.id,
            description=description,
            transaction_date=transaction_date if transaction_date else date.today()
        )
        session.add(transaction)
        await session.commit()
        await session.refresh(transaction)
        return transaction
    
    
async def get_transactions_summary_by_type(user_id: int, transaction_type: str) -> List[dict]:
    """
    Retrieves all transactions of a specific type for a user.
    Returns list of dictionaries to avoid session issues.
    """
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Transaction, Category.name_uz.label('category_name'))
            .outerjoin(Category, Transaction.category_id == Category.id)
            .where(
                Transaction.user_id == user_id,
                Transaction.type == transaction_type
            )
        )
        
        transactions_data = []
        for transaction, category_name in result.all():
            transactions_data.append({
                "id": transaction.id,
                "amount": float(transaction.amount),
                "currency": transaction.currency,
                "type": transaction.type,
                "category_name": category_name or "Kategoriyasiz",
                "description": transaction.description,
                "transaction_date": transaction.transaction_date
            })
        return transactions_data
    
    
async def get_all_transactions(user_id: int) -> List[dict]:
    """
    Retrieves all transactions for a user with category information.
    Returns list of dictionaries to avoid session issues.
    """
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Transaction, Category.name_uz.label('category_name'))
            .outerjoin(Category, Transaction.category_id == Category.id)
            .where(Transaction.user_id == user_id)
            .order_by(desc(Transaction.transaction_date))
        )
        
        transactions_data = []
        for transaction, category_name in result.all():
            transactions_data.append({
                "id": transaction.id,
                "amount": float(transaction.amount),
                "currency": transaction.currency,
                "type": transaction.type,
                "category_name": category_name or "Kategoriyasiz",
                "description": transaction.description,
                "transaction_date": transaction.transaction_date
            })
        return transactions_data
    

async def get_recent_transactions(user_id: int, limit: int = 5, offset: int = 0) -> List[dict]:
    """
    Retrieves the most recent transactions for a user with pagination.
    """
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Transaction, Category.name_uz.label('category_name'))
            .outerjoin(Category, Transaction.category_id == Category.id)
            .where(Transaction.user_id == user_id)
            .order_by(desc(Transaction.transaction_date))
            .offset(offset)
            .limit(limit)
        )
        
        transactions_data = []
        for transaction, category_name in result.all():
            transactions_data.append({
                "id": transaction.id,
                "amount": float(transaction.amount),
                "currency": transaction.currency,
                "type": transaction.type,
                "category_name": category_name or "Kategoriyasiz",
                "description": transaction.description,
                "transaction_date": transaction.transaction_date
            })
        return transactions_data

async def count_transactions(user_id: int) -> int:
    """
    Counts the total number of transactions for a user.
    """
    async with AsyncSessionLocal() as session:
        count = await session.scalar(
            select(func.count()).select_from(Transaction).where(Transaction.user_id == user_id)
        )
        return count or 0
    

async def get_monthly_summary_by_currency(user_id: int, year: int, month: int) -> Dict[str, Dict[str, float]]:
    """
    Calculates total income, total expenses, and net balance for a given month, grouped by currency.
    Returns a dictionary structured as:
    {'UZS': {'income': 0.0, 'expense': 0.0, 'balance': 0.0}, 'USD': ...}
    """
    async with AsyncSessionLocal() as session:
        summary_stmt = select(
            Transaction.currency,
            func.sum(case((Transaction.type == 'income', Transaction.amount), else_=0.0)).label('total_income'),
            func.sum(case((Transaction.type == 'expense', Transaction.amount), else_=0.0)).label('total_expense')
        ).where(
            Transaction.user_id == user_id,
            extract('year', Transaction.transaction_date) == year,
            extract('month', Transaction.transaction_date) == month
        ).group_by(
            Transaction.currency
        )
        
        result = await session.execute(summary_stmt)
        
        summary_data = {}
        for currency, total_income, total_expense in result.all():
            income = float(total_income) if total_income is not None else 0.0
            expense = float(total_expense) if total_expense is not None else 0.0
            balance = income - expense
            summary_data[currency] = {
                'income': income,
                'expense': expense,
                'balance': balance
            }
        
        return summary_data

# --- Daily Transaction Scheduler ---
async def check_for_daily_transactions(user_id: int) -> bool:
    """
    Checks if a user has any transactions recorded for the current day.
    """
    today = date.today()
    async with AsyncSessionLocal() as session:
        count = await session.scalar(
            select(func.count()).select_from(Transaction).where(
                Transaction.user_id == user_id,
                func.date(Transaction.transaction_date) == today
            )
        )
        return count > 0

async def get_all_users() -> List[int]:
    """
    Retrieves a list of all unique user IDs from the transactions table.
    """
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Transaction.user_id).distinct()
        )
        return [row[0] for row in result.all()]