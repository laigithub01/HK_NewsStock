from datetime import date, datetime

from sqlalchemy import Date, DateTime, Integer, String, Text
from sqlalchemy.types import Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from typing import Optional


class IPO(Base):
    __tablename__ = "ipos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), comment="新股名称")
    code: Mapped[str] = mapped_column(String(50), unique=True, comment="股票代码")
    price_low: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True, comment="招股价下限")
    price_high: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True, comment="招股价上限")
    shares_per_lot: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, comment="每手股数")
    entry_fee: Mapped[Optional[float]] = mapped_column(Numeric(12, 2), nullable=True, comment="入场费")
    subscription_start: Mapped[Optional[date]] = mapped_column(Date, nullable=True, comment="招股开始")
    subscription_end: Mapped[Optional[date]] = mapped_column(Date, nullable=True, comment="招股结束")
    listing_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True, comment="上市日")
    sponsor: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, comment="保荐人")
    cornerstone_info: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="基石投资者")
    cornerstone_ratio: Mapped[Optional[float]] = mapped_column(Numeric(5, 2), nullable=True, comment="基石占比")
    margin_ratio: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True, comment="孖展超购倍数")
    cash_ratio: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True, comment="现金超购倍数")
    data_source: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, comment="数据来源")
    data_timestamp: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True, comment="数据时间")
    fundraising_amount: Mapped[Optional[float]] = mapped_column(Numeric(15, 2), nullable=True, comment="募资额")
    sector: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, comment="板块")
    status: Mapped[str] = mapped_column(
        String(50), default="subscribing", comment="状态: subscribing/priced/listing/listed"
    )
    heat_tag: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, comment="热度标签")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now, onupdate=datetime.now, comment="更新时间"
    )

    analysis = relationship("IPOAnalysis", back_populates="ipo", uselist=False)