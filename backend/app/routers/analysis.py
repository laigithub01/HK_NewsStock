from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.analysis import IPOAnalysis
from app.models.ipo import IPO
from app.schemas.analysis import (
    CostCalculation,
    IPOAnalysisSchema,
    RiskAssessment,
    StrategyRatingResult,
)

router = APIRouter(prefix="/analysis", tags=["Analysis"])


@router.get("/{ipo_id}")
def get_analysis(ipo_id: int, db: Session = Depends(get_db)):
    """获取指定 IPO 的分析结果"""
    analysis = db.query(IPOAnalysis).filter(IPOAnalysis.ipo_id == ipo_id).first()
    if analysis:
        return analysis
    raise HTTPException(status_code=404, detail="Analysis not found for this IPO")


@router.post("/{ipo_id}/generate", response_model=IPOAnalysisSchema)
def generate_analysis(ipo_id: int, db: Session = Depends(get_db)):
    """生成指定 IPO 的完整分析"""
    ipo = db.query(IPO).filter(IPO.id == ipo_id).first()
    if not ipo:
        raise HTTPException(status_code=404, detail="IPO not found")

    # 运行分析引擎
    clawback = analysis_engine.clawback_analysis(ipo.margin_ratio)
    rating = analysis_engine.strategy_rating(ipo.margin_ratio, ipo.entry_fee, ipo.sector)
    cost = analysis_engine.cost_calculation(ipo.entry_fee)
    risk = analysis_engine.risk_assessment(ipo.sponsor, ipo.sector, ipo.margin_ratio)

    # 检查是否已有分析记录
    existing = db.query(IPOAnalysis).filter(IPOAnalysis.ipo_id == ipo_id).first()
    if existing:
        # 更新现有分析
        existing.clawback_level = clawback["clawback_level"]
        existing.clawback_ratio = clawback["clawback_ratio"]
        existing.strategy_rating = rating["rating"]
        existing.rating_score = rating["score"]
        existing.cost_estimate = cost["total_cost"]
        existing.margin_interest = cost["margin_interest"]
        existing.break_even_return = cost["break_even_pct"]
        existing.risk_level = risk["risk_level"]
        existing.risk_factors = "; ".join(risk["risk_factors"])
        existing.recommendation = risk["recommendation"]
        existing.summary = rating["summary"]
        analysis = existing
    else:
        # 创建新分析
        analysis = IPOAnalysis(
            ipo_id=ipo_id,
            clawback_level=clawback["clawback_level"],
            clawback_ratio=clawback["clawback_ratio"],
            strategy_rating=rating["rating"],
            rating_score=rating["score"],
            cost_estimate=cost["total_cost"],
            margin_interest=cost["margin_interest"],
            break_even_return=cost["break_even_pct"],
            risk_level=risk["risk_level"],
            risk_factors="; ".join(risk["risk_factors"]),
            recommendation=risk["recommendation"],
            summary=rating["summary"],
        )
        db.add(analysis)

    # 同步热度标签
    ipo.heat_tag = rating["heat_tag"]

    db.commit()
    db.refresh(analysis)
    return analysis


@router.post("/clawback")
def run_clawback_analysis(
    margin_ratio: Decimal = Query(..., description="孖展超购倍数"),
):
    """回拨机制推演"""
    result = analysis_engine.clawback_analysis(margin_ratio)
    return result


@router.post("/strategy-rating", response_model=StrategyRatingResult)
def run_strategy_rating(
    ipo_id: int = Query(...),
    ipo_name: str = Query(...),
    margin_ratio: Optional[Decimal] = Query(None),
    entry_fee: Optional[Decimal] = Query(None),
    sector: Optional[str] = Query(None),
):
    """策略评级"""
    result = analysis_engine.strategy_rating(margin_ratio, entry_fee, sector)
    return StrategyRatingResult(
        ipo_id=ipo_id,
        ipo_name=ipo_name,
        rating=result["rating"],
        score=result["score"],
        heat_tag=result["heat_tag"],
        summary=result["summary"],
    )


@router.post("/cost-calculate", response_model=CostCalculation)
def run_cost_calculation(
    entry_fee: Decimal = Query(..., description="入场费"),
    margin_times: int = Query(10, description="孖展倍数"),
    interest_rate: Decimal = Query(Decimal("3.88"), description="年化利率(%)"),
    interest_days: int = Query(7, description="计息天数"),
):
    """成本测算"""
    result = analysis_engine.cost_calculation(entry_fee, margin_times, interest_rate, interest_days)
    return CostCalculation(
        ipo_id=0,
        ipo_name="",
        entry_fee=result["entry_fee"],
        margin_times=result["margin_times"],
        interest_rate=result["interest_rate"],
        interest_days=result["interest_days"],
        total_margin_amount=result["total_margin_amount"],
        margin_interest=result["margin_interest"],
        application_fee=result["application_fee"],
        total_cost=result["total_cost"],
        break_even_pct=result["break_even_pct"],
    )


@router.post("/risk-assessment", response_model=RiskAssessment)
def run_risk_assessment(
    ipo_id: int = Query(...),
    ipo_name: str = Query(...),
    sponsor: Optional[str] = Query(None),
    sector: Optional[str] = Query(None),
    margin_ratio: Optional[Decimal] = Query(None),
):
    """风险评估"""
    result = analysis_engine.risk_assessment(sponsor, sector, margin_ratio)
    return RiskAssessment(
        ipo_id=ipo_id,
        ipo_name=ipo_name,
        risk_level=result["risk_level"],
        risk_score=result["risk_score"],
        risk_factors=result["risk_factors"],
        recommendation=result["recommendation"],
        details=result["details"],
    )