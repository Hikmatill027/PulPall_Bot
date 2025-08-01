from datetime import datetime
from sqlalchemy import BigInteger, Boolean, Column, Date, DateTime, Numeric, String, Text, ForeignKey, UniqueConstraint, Integer
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'

    id = Column(BigInteger, primary_key=True, index=True, autoincrement=False) # Telegram user ID
    username = Column(String, nullable=True)
    first_name = Column(String, nullable=True)
    last_name = Column(String, nullable=True)
    language_code = Column(String, default='uz', nullable=False)
    joined_at = Column(DateTime, default=datetime.now, nullable=False)
    reminder_time = Column(String, nullable=True) # e.g., "19:00"
    reminder_enabled = Column(Boolean, default=True, nullable=False)
    monthly_budget_amount = Column(Numeric(10, 2), nullable=True) # Up to 10 digits, 2 decimal places
    monthly_budget_currency = Column(String, nullable=True) # e.g., "UZS"
    # To track when the user was last prompted for budget for a given month
    last_prompted_budget_month = Column(String, nullable=True) # Format: YYYY-MM
    # To track when the last analytical insight was sent
    last_proactive_analysis_date = Column(DateTime, nullable=True)

    transactions = relationship("Transaction", back_populates="user", cascade="all, delete-orphan")
    categories = relationship("Category", back_populates="user", cascade="all, delete-orphan", foreign_keys="[Category.user_id]") # For custom categories
    savings_goals = relationship("SavingsGoal", back_populates="user", cascade="all, delete-orphan")


class Category(Base):
    __tablename__ = 'categories'

    id = Column(Integer, primary_key=True, autoincrement=True)
    name_uz = Column(String, nullable=False)
    type = Column(String, nullable=False) # 'expense' or 'income'
    is_predefined = Column(Boolean, default=True, nullable=False)
    user_id = Column(BigInteger, ForeignKey('users.id', ondelete='CASCADE'), nullable=True) # Null for predefined, links to user for custom
    
    user = relationship("User", back_populates="categories", foreign_keys=[user_id])
    transactions = relationship("Transaction", back_populates="category")


class Transaction(Base):
    __tablename__ = 'transactions'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    type = Column(String, nullable=False) # 'expense' or 'income'
    amount = Column(Numeric(10, 2), nullable=False) # Original amount (e.g., 10 USD)
    currency = Column(String, nullable=False) # Original currency (e.g., "USD")
    category_id = Column(Integer, ForeignKey('categories.id'), nullable=True) # Null if no category selected
    description = Column(Text, nullable=True)
    transaction_date = Column(DateTime, default=datetime.now(), nullable=False)
    created_at = Column(DateTime, default=datetime.now, nullable=False)

    user = relationship("User", back_populates="transactions")
    category = relationship("Category", back_populates="transactions")


class SavingsGoal(Base): # Will be used in future enhancements
    __tablename__ = 'savings_goals'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    name = Column(String, nullable=False)
    target_amount = Column(Numeric(10, 2), nullable=False) # Target amount in UZS
    target_currency = Column(String, nullable=False) # Original target currency (e.g., "USD")
    target_date = Column(Date, nullable=True)
    current_contribution = Column(Numeric(10, 2), default=0.0, nullable=False)
    created_at = Column(DateTime, default=datetime.now, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    user = relationship("User", back_populates="savings_goals")