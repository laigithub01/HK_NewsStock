from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


class HistoricalPerformanceSchema(BaseModel):
    id: int
    name: str
    code: str
    listing_date: Optional[date] = None
    offer_price: Optional[Decimal] = None
    first_day_open: Optional[Decimal] = None
    first_day_close: Optional[Decimal] = None
    first_day_change: Optional[Decimal] = None
    subscription_ratio: Optional[Decimal] = None
    margin_ratio: Optional[Decimal] = None
    sector: Optional[str] = None
    sponsor: Optional[str] = None
    profit_1w: Optional[Decimal] = None
    profit_1m: Optional[Decimal] = None

    class Config:
        from_attributes = True


class StrategyAccuracySchema(BaseModel):
    id: int
    strategy_name: str
    total_predictions: int
    correct_predictions: int
    accuracy_rate: Decimal
    period_start: date
    period_end: date

    class Config:
        from_attributes = True


class BacktestResult(BaseModel):
    strategy_name: str = Field(..., description="策略名称")
    total_count: int = Field(..., description="回测总数")
    positive_count: int = Field(..., description="正收益数量")
    negative_count: int = Field(..., description="负收益数量")
    positive_rate: Decimal = Field(..., description="正收益占比(%)")
    avg_return: Decimal = Field(..., description="平均收益率(%)")
    max_return: Decimal = Field(..., description="最大收益率(%)")
    min_return: Decimal = Field(..., description="最小收益率(%)")
    median_return: Decimal = Field(..., description="中位收益率(%)")