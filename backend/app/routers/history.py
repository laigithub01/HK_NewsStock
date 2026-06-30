from datetime import date
from decimal import Decimal
from statistics import median
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.history import HistoricalPerformance, StrategyAccuracy
from app.schemas.history import (
    BacktestResult,
    HistoricalPerformanceSchema,
    StrategyAccuracySchema,
)

router = APIRouter(prefix="/history", tags=["History"])


@router.get("/")
def list_history_mock(db: Session = Depends(get_db)):
    """获取历史表现列表（从数据库读取，每日19:00同步更新）"""
    performances = db.query(HistoricalPerformance).order_by(
        HistoricalPerformance.listing_date.desc()
    ).all()
    if performances:
        return performances
    return []


@router.get("/accuracy")
def get_accuracy_mock(db: Session = Depends(get_db)):
    """获取策略准确率（从数据库读取）"""
    accuracies = db.query(StrategyAccuracy).order_by(
        StrategyAccuracy.created_at.desc()
    ).all()
    if accuracies:
        return accuracies
    return []


@router.get("/performances", response_model=list[HistoricalPerformanceSchema])
def list_performances(
    sector: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """获取历史 IPO 表现列表"""
    query = db.query(HistoricalPerformance)

    if sector:
        query = query.filter(HistoricalPerformance.sector == sector)
    if date_from:
        query = query.filter(HistoricalPerformance.listing_date >= date_from)
    if date_to:
        query = query.filter(HistoricalPerformance.listing_date <= date_to)

    return query.order_by(HistoricalPerformance.listing_date.desc()).offset(skip).limit(limit).all()


@router.get("/performances/mock", response_model=list[HistoricalPerformanceSchema])
def list_mock_performances(db: Session = Depends(get_db)):
    """获取历史表现数据（从数据库读取）"""
    return db.query(HistoricalPerformance).order_by(
        HistoricalPerformance.listing_date.desc()
    ).limit(100).all()


@router.get("/performances/{performance_id}", response_model=HistoricalPerformanceSchema)
def get_performance(performance_id: int, db: Session = Depends(get_db)):
    """获取单条历史表现记录"""
    performance = db.query(HistoricalPerformance).filter(HistoricalPerformance.id == performance_id).first()
    if not performance:
        raise HTTPException(status_code=404, detail="Historical performance not found")
    return performance


@router.get("/accuracies", response_model=list[StrategyAccuracySchema])
def list_accuracies(db: Session = Depends(get_db)):
    """获取策略准确率列表"""
    return db.query(StrategyAccuracy).order_by(StrategyAccuracy.created_at.desc()).all()


@router.get("/accuracies/{accuracy_id}", response_model=StrategyAccuracySchema)
def get_accuracy(accuracy_id: int, db: Session = Depends(get_db)):
    """获取单条策略准确率记录"""
    accuracy = db.query(StrategyAccuracy).filter(StrategyAccuracy.id == accuracy_id).first()
    if not accuracy:
        raise HTTPException(status_code=404, detail="Strategy accuracy not found")
    return accuracy


@router.get("/backtest", response_model=BacktestResult)
def run_backtest(
    sector: Optional[str] = Query(None, description="筛选特定板块"),
    date_from: Optional[date] = Query(None, description="开始日期"),
    date_to: Optional[date] = Query(None, description="结束日期"),
    db: Session = Depends(get_db),
):
    """运行历史回测"""
    query = db.query(HistoricalPerformance)

    if sector:
        query = query.filter(HistoricalPerformance.sector == sector)
    if date_from:
        query = query.filter(HistoricalPerformance.listing_date >= date_from)
    if date_to:
        query = query.filter(HistoricalPerformance.listing_date <= date_to)

    performances = query.all()

    if not performances:
        raise HTTPException(status_code=404, detail="No historical data found for backtest")

    total_count = len(performances)
    first_day_changes = [
        p.first_day_change for p in performances if p.first_day_change is not None
    ]

    if not first_day_changes:
        raise HTTPException(status_code=404, detail="No first-day change data available")

    positive_count = sum(1 for c in first_day_changes if c > 0)
    negative_count = sum(1 for c in first_day_changes if c < 0)
    avg_return = sum(first_day_changes) / len(first_day_changes)
    max_return = max(first_day_changes)
    min_return = min(first_day_changes)
    median_return = Decimal(str(median([float(c) for c in first_day_changes])))

    positive_rate = (Decimal(str(positive_count)) / Decimal(str(len(first_day_changes)))) * 100

    return BacktestResult(
        strategy_name="首日涨跌幅策略",
        total_count=total_count,
        positive_count=positive_count,
        negative_count=negative_count,
        positive_rate=positive_rate.quantize(Decimal("0.01")),
        avg_return=avg_return.quantize(Decimal("0.01")),
        max_return=max_return.quantize(Decimal("0.01")),
        min_return=min_return.quantize(Decimal("0.01")),
        median_return=median_return.quantize(Decimal("0.01")),
    )


@router.get("/backtest/sector-comparison")
def sector_comparison(db: Session = Depends(get_db)):
    """板块回测对比"""
    performances = db.query(HistoricalPerformance).all()

    sector_data: dict = {}
    for p in performances:
        sector = p.sector or "未知"
        if sector not in sector_data:
            sector_data[sector] = {"count": 0, "total_change": Decimal("0"), "positive_count": 0}
        sector_data[sector]["count"] += 1
        if p.first_day_change is not None:
            sector_data[sector]["total_change"] += p.first_day_change
            if p.first_day_change > 0:
                sector_data[sector]["positive_count"] += 1

    result = []
    for sector, data in sector_data.items():
        avg_change = data["total_change"] / data["count"] if data["count"] > 0 else 0
        positive_rate = (
            (Decimal(str(data["positive_count"])) / Decimal(str(data["count"]))) * 100
            if data["count"] > 0
            else 0
        )
        result.append(
            {
                "sector": sector,
                "count": data["count"],
                "avg_first_day_change": round(float(avg_change), 2),
                "positive_rate": round(float(positive_rate), 2),
            }
        )

    return sorted(result, key=lambda x: x["avg_first_day_change"], reverse=True)