from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


class IPOBase(BaseModel):
    name: str = Field(..., description="新股名称")
    code: str = Field(..., description="股票代码")
    price_low: Optional[float] = Field(None, description="招股价下限")
    price_high: Optional[float] = Field(None, description="招股价上限")
    shares_per_lot: Optional[int] = Field(None, description="每手股数")
    entry_fee: Optional[float] = Field(None, description="入场费")
    subscription_start: Optional[date] = Field(None, description="招股开始")
    subscription_end: Optional[date] = Field(None, description="招股结束")
    listing_date: Optional[date] = Field(None, description="上市日")
    sponsor: Optional[str] = Field(None, description="保荐人")
    cornerstone_info: Optional[str] = Field(None, description="基石投资者")
    cornerstone_ratio: Optional[Decimal] = Field(None, description="基石占比")
    margin_ratio: Optional[Decimal] = Field(None, description="孖展超购倍数")
    cash_ratio: Optional[Decimal] = Field(None, description="现金超购倍数")
    data_source: Optional[str] = Field(None, description="数据来源")
    fundraising_amount: Optional[Decimal] = Field(None, description="募资额")
    sector: Optional[str] = Field(None, description="板块")
    status: str = Field("subscribing", description="状态")
    heat_tag: Optional[str] = Field(None, description="热度标签")


class IPOCreate(IPOBase):
    pass


class IPOUpdate(BaseModel):
    name: Optional[str] = None
    price_low: Optional[Decimal] = None
    price_high: Optional[Decimal] = None
    shares_per_lot: Optional[int] = None
    entry_fee: Optional[Decimal] = None
    subscription_start: Optional[date] = None
    subscription_end: Optional[date] = None
    listing_date: Optional[date] = None
    sponsor: Optional[str] = None
    cornerstone_info: Optional[str] = None
    cornerstone_ratio: Optional[Decimal] = None
    margin_ratio: Optional[Decimal] = None
    cash_ratio: Optional[Decimal] = None
    data_source: Optional[str] = None
    fundraising_amount: Optional[Decimal] = None
    sector: Optional[str] = None
    status: Optional[str] = None
    heat_tag: Optional[str] = None


class IPOList(IPOBase):
    id: int
    data_timestamp: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class IPODetail(IPOList):
    data_timestamp: Optional[datetime] = None
    analysis: Optional["IPOAnalysisSchema"] = None

    class Config:
        from_attributes = True


class IPOFilter(BaseModel):
    status: Optional[str] = None
    sector: Optional[str] = None
    heat_tag: Optional[str] = None
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    min_margin_ratio: Optional[Decimal] = None
    max_margin_ratio: Optional[Decimal] = None


from app.schemas.analysis import IPOAnalysisSchema

IPODetail.model_rebuild()