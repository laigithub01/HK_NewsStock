from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.types import Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from typing import Optional


class IPOAnalysis(Base):
    __tablename__ = "ipo_analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ipo_id: Mapped[int] = mapped_column(Integer, ForeignKey("ipos.id"), unique=True)
    clawback_level: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, comment="回拨级别")
    clawback_ratio: Mapped[Optional[float]] = mapped_column(Numeric(5, 2), nullable=True, comment="回拨比例")
    strategy_rating: Mapped[Optional[str]] = mapped_column(String(10), nullable=True, comment="策略评级: A/B/C/D")
    rating_score: Mapped[Optional[float]] = mapped_column(Numeric(5, 2), nullable=True, comment="评级分数")
    cost_estimate: Mapped[Optional[float]] = mapped_column(Numeric(12, 2), nullable=True, comment="预估成本")
    margin_interest: Mapped[Optional[float]] = mapped_column(Numeric(12, 2), nullable=True, comment="孖展利息")
    break_even_return: Mapped[Optional[float]] = mapped_column(Numeric(5, 2), nullable=True, comment="打和点(%)")
    risk_level: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, comment="风险等级: low/medium/high")
    risk_factors: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="风险因素")
    recommendation: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, comment="建议: subscribe/neutral/avoid")
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="分析摘要")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    ipo: Mapped["IPO"] = relationship("IPO", back_populates="analysis")