from aiogram import Bot
from sqlalchemy import create_engine, Column, Integer, String, Float, ForeignKey, DateTime
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from datetime import datetime

# Инициализация БД
Base = declarative_base()

# Определение моделей ДО создания engine
class User(Base):
    __tablename__ = 'users'
    user_id = Column(Integer, primary_key=True)
    username = Column(String)
    full_name = Column(String)
    phone = Column(String)
    join_date = Column(DateTime, default=datetime.now)
    balance = Column(Float, default=0)
    referrer_id = Column(Integer, ForeignKey('users.user_id'), nullable=True)
    referrals = relationship('Referral', foreign_keys='Referral.referrer_id')

class Referral(Base):
    __tablename__ = 'referrals'
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.user_id'))
    referrer_id = Column(Integer, ForeignKey('users.user_id'))
    level = Column(Integer)

class Admin(Base):
    __tablename__ = 'admins'
    user_id = Column(Integer, primary_key=True)

# Только после определения всех моделей создаем engine и таблицы
engine = create_engine('sqlite:///ref_bot.db', connect_args={"check_same_thread": False})
Base.metadata.create_all(engine)  # Это создаст все таблицы
Session = sessionmaker(bind=engine, expire_on_commit=False)

# Остальные функции остаются без изменений
async def create_referral_chain(user_id: int, referrer_id: int, session):
    """Создание цепочки рефералов для 3 уровней"""
    for level in range(1, 4):
        current_referrer = await get_referrer_by_level(referrer_id, level - 1, session)
        if current_referrer:
            session.add(Referral(
                user_id=user_id,
                referrer_id=current_referrer.user_id,
                level=level
            ))
    session.commit()

async def get_referrer_by_level(user_id: int, level: int, session):
    """Поиск реферера на указанном уровне"""
    if level == 0:
        return session.query(User).filter(User.user_id == user_id).first()

    user = session.query(User).filter(User.user_id == user_id).first()
    if not user or not user.referrer_id:
        return None

    if level == 1:
        return session.query(User).filter(User.user_id == user.referrer_id).first()
    else:
        return await get_referrer_by_level(user.referrer_id, level - 1, session)

async def process_referral_bonuses(user_id: int, amount: float, session, bot):
    """Распределение бонусов по уровням"""
    rates = {1: 10000, 2: 1000, 3: 500}

    for level in range(1, 4):
        referrer = await get_referrer_by_level(user_id, level, session)
        if referrer:
            # bonus = amount * rates[level]
            referrer.balance += rates[level]
            session.commit()
            await bot.send_message(
                chat_id=referrer.user_id,
                text=f"Поздравляем! Вам начислено: {rates[level]:.2f}\n\n"
                     f"Ваш Баланс: {referrer.balance:.2f}\n"
            )