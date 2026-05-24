"""
Lab 7: Dimensional Model / Star Schema for Financial Alpha Tracker
Tables: fact_prices, dim_stock, dim_date, dim_sector
"""

from sqlalchemy import create_engine, Column, Integer, String, Float, Date, Boolean, ForeignKey, text
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()
ENGINE = create_engine("sqlite:///alpha_tracker.db", echo=False)


# ---------- DIMENSION TABLES ----------

class DimStock(Base):
    __tablename__ = "dim_stock"
    stock_id    = Column(Integer, primary_key=True, autoincrement=True)
    ticker      = Column(String, unique=True, nullable=False)
    company     = Column(String)
    sector      = Column(String)
    industry    = Column(String)
    country     = Column(String)
    is_benchmark = Column(Boolean, default=False)


class DimDate(Base):
    __tablename__ = "dim_date"
    date_id   = Column(Integer, primary_key=True, autoincrement=True)
    date      = Column(Date, unique=True, nullable=False)
    year      = Column(Integer)
    month     = Column(Integer)
    quarter   = Column(Integer)
    week      = Column(Integer)
    day_of_week = Column(Integer)


class FactPrice(Base):
    __tablename__ = "fact_prices"
    price_id   = Column(Integer, primary_key=True, autoincrement=True)
    stock_id   = Column(Integer, ForeignKey("dim_stock.stock_id"))
    date_id    = Column(Integer, ForeignKey("dim_date.date_id"))
    open       = Column(Float)
    high       = Column(Float)
    low        = Column(Float)
    close      = Column(Float)
    volume     = Column(Float)
    daily_return = Column(Float)   # % daily return


def init_db():
    Base.metadata.create_all(ENGINE)


def get_session():
    Session = sessionmaker(bind=ENGINE)
    return Session()