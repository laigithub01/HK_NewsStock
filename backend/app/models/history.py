from datetime import date, datetime

from sqlalchemy import Date, DateTime, Integer, String
from sqlalchemy.types import Numeric
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from typing import Optional


class HistoricalPerformance(Base):
    """IPO历史表现记录"""

    __tablename__ = "historical_performances"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), comment="新股名称")
    code: Mapped[str] = mapped_column(String(50), comment="股票代码")
    listing_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True, comment="上市日期")
    offer_price: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True, comment="发行价")
    first_day_open: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True, comment="首日开盘价")
    first_day_close: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True, comment="首日收盘价")
    first_day_change: Mapped[Optional[float]] = mapped_column(Numeric(5, 2), nullable=True, comment="首日涨跌幅(%)")
    first_day_volume: Mapped[Optional[float]] = mapped_column(Numeric(15, 2), nullable=True, comment="首日成交量")
    subscription_ratio: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True, comment="认购倍数")
    margin_ratio: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True, comment="孖展超购倍数")
    sector: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, comment="板块")
    sponsor: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, comment="保荐人")
    profit_1w: Mapped[Optional[float]] = mapped_column(Numeric(5, 2), nullable=True, comment="首周收益(%)")
    profit_1m: Mapped[Optional[float]] = mapped_column(Numeric(5, 2), nullable=True, comment="首月收益(%)")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class StrategyAccuracy(Base):
    """策略准确率记录"""

    __tablename__ = "strategy_accuracies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    strategy_name: Mapped[str] = mapped_column(String(100), comment="策略名称")
    total_predictions: Mapped[int] = mapped_column(Integer, comment="总预测次数")
    correct_predictions: Mapped[int] = mapped_column(Integer, comment="正确次数")
    accuracy_rate: Mapped[float] = mapped_column(Numeric(5, 2), comment="准确率(%)")
    period_start: Mapped[date] = mapped_column(Date, comment="统计开始")
    period_end: Mapped[date] = mapped_column(Date, comment="统计结束")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)