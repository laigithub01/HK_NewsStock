from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


class IPOAnalysisSchema(BaseModel):
    id: int
    ipo_id: int
    clawback_level: Optional[str] = None
    clawback_ratio: Optional[Decimal] = None
    strategy_rating: Optional[str] = None
    rating_score: Optional[Decimal] = None
    cost_estimate: Optional[Decimal] = None
    margin_interest: Optional[Decimal] = None
    break_even_return: Optional[Decimal] = None
    risk_level: Optional[str] = None
    risk_factors: Optional[str] = None
    recommendation: Optional[str] = None
    summary: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class StrategyRatingResult(BaseModel):
    ipo_id: int
    ipo_name: str
    rating: str = Field(..., description="策略评级: A/B/C/D")
    score: Decimal = Field(..., description="评级分数(0-100)")
    heat_tag: str = Field(..., description="热度标签")
    summary: str = Field(..., description="评级说明")


class CostCalculation(BaseModel):
    ipo_id: int
    ipo_name: str
    entry_fee: Decimal = Field(..., description="入场费")
    margin_times: int = Field(..., description="孖展倍数")
    interest_rate: Decimal = Field(..., description="年化利率(%)")
    interest_days: int = Field(..., description="计息天数")
    total_margin_amount: Decimal = Field(..., description="孖展总金额")
    margin_interest: Decimal = Field(..., description="孖展利息")
    application_fee: Decimal = Field(..., description="申购手续费")
    total_cost: Decimal = Field(..., description="总成本")
    break_even_pct: Decimal = Field(..., description="打和点(%)")


class RiskAssessment(BaseModel):
    ipo_id: int
    ipo_name: str
    risk_level: str = Field(..., description="风险等级: low/medium/high")
    risk_score: int = Field(..., description="风险分数(0-100)")
    risk_factors: list[str] = Field(..., description="风险因素列表")
    recommendation: str = Field(..., description="建议")
    details: str = Field(..., description="风险评估详情")