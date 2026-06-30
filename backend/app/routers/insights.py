"""
市场洞察 API — 所有端点直接从数据库读取
数据每日 19:00 由 sync_data.py 更新
"""
from datetime import date, timedelta
from decimal import Decimal
from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.ipo import IPO
from app.models.history import HistoricalPerformance

router = APIRouter(prefix="/insights", tags=["Insights"])


def _get_all_ipos(db: Session) -> list:
    """获取全部 IPO 数据"""
    return db.query(IPO).order_by(IPO.updated_at.desc()).all()


@router.get("/market-overview")
def get_market_overview(db: Session = Depends(get_db)):
    """市场概览（从数据库读取）"""
    ipos = _get_all_ipos(db)
    total = len(ipos)
    if total == 0:
        return {"total_ipos": 0, "message": "暂无IPO数据"}

    margins = [float(i.margin_ratio) for i in ipos if i.margin_ratio]
    avg_margin = sum(margins) / len(margins) if margins else 0
    hot_count = sum(1 for i in ipos if i.heat_tag and "火热" in i.heat_tag)
    cold_count = sum(1 for i in ipos if i.heat_tag and "冷清" in i.heat_tag)

    return {
        "total_ipos": total,
        "hot_count": hot_count,
        "cold_count": cold_count,
        "average_margin_ratio": round(avg_margin, 1),
        "market_sentiment": "hot" if avg_margin > 100 else ("neutral" if avg_margin > 15 else "cold"),
        "summary": f"共{total}只IPO，火热{hot_count}只，冷清{cold_count}只，平均超购{avg_margin:.0f}x",
    }


@router.get("/hot-sectors")
def get_hot_sectors(db: Session = Depends(get_db)):
    """热门板块（从数据库读取）"""
    ipos = _get_all_ipos(db)
    sector_stats: dict = {}
    for ipo in ipos:
        sector = (ipo.sector or "").strip()
        if not sector:
            continue
        if sector not in sector_stats:
            sector_stats[sector] = {"count": 0, "margins": []}
        sector_stats[sector]["count"] += 1
        if ipo.margin_ratio:
            sector_stats[sector]["margins"].append(float(ipo.margin_ratio))

    result = []
    for sector, stats in sector_stats.items():
        avg = sum(stats["margins"]) / len(stats["margins"]) if stats["margins"] else 0
        result.append({
            "sector": sector,
            "count": stats["count"],
            "avg_margin_ratio": round(avg, 1),
            "has_data": len(stats["margins"]) > 0,
        })

    return sorted(result, key=lambda x: (x["has_data"], x["avg_margin_ratio"]), reverse=True)


@router.get("/calendar")
def get_ipo_calendar(db: Session = Depends(get_db)):
    """IPO 日历"""
    ipos = _get_all_ipos(db)
    calendar = []
    for ipo in ipos:
        if not ipo.subscription_end and not ipo.listing_date:
            continue
        calendar.append({
            "name": ipo.name,
            "code": ipo.code,
            "subscription_start": str(ipo.subscription_start) if ipo.subscription_start else None,
            "subscription_end": str(ipo.subscription_end) if ipo.subscription_end else None,
            "listing_date": str(ipo.listing_date) if ipo.listing_date else None,
            "status": ipo.status or "subscribing",
            "entry_fee": float(ipo.entry_fee) if ipo.entry_fee else None,
        })

    # 按上市日期排序
    calendar.sort(key=lambda x: x["listing_date"] or "9999")
    return calendar


@router.get("/glossary")
def get_glossary():
    """情绪词典（静态数据）"""
    return {
        "glossary": [
            {"signal": "孖展超购>1,000倍", "meaning": "散户疯抢，中签如中彩票，暗盘大概率暴涨"},
            {"signal": "孖展超购100-500倍", "meaning": "热度很高，中签率低，首日大概率吃肉"},
            {"signal": "孖展超购<15倍", "meaning": "没人要的冷门票，大概率破发或平收"},
            {"signal": "国配提早截飞", "meaning": "机构在抢货，暗盘大概率高开"},
            {"signal": "招股最后半日孖展暴增", "meaning": "保荐人或大户在催飞，表面繁荣需警惕"},
            {"signal": "引入多家知名基石", "meaning": "有长线资金背书，上市后抛压较小"},
        ]
    }


@router.get("/sector")
def get_sector_analysis(db: Session = Depends(get_db)):
    """板块联动分析（基于数据库）"""
    ipos = _get_all_ipos(db)
    sector_ipos: dict = {}
    for ipo in ipos:
        sector = (ipo.sector or "").strip()
        if not sector:
            continue
        if sector not in sector_ipos:
            sector_ipos[sector] = {"names": [], "margins": []}
        sector_ipos[sector]["names"].append(ipo.name)
        if ipo.margin_ratio:
            sector_ipos[sector]["margins"].append(float(ipo.margin_ratio))

    sector_linking = []
    for sector, data in sector_ipos.items():
        names = data["names"]
        if len(names) < 2:
            continue
        margins = data["margins"]
        avg_m = sum(margins) / len(margins) if margins else 0
        hot = "火热" if avg_m > 100 else ("温和" if avg_m > 15 else "冷清")
        sector_linking.append({
            "sector": sector,
            "ipos": names[:5],
            "analysis": f"共{len(names)}只，平均超购{avg_m:.0f}x，板块{hot}",
        })

    sector_linking.sort(key=lambda x: len(x["ipos"]), reverse=True)
    return {"sector_linking": sector_linking[:5] if sector_linking else [
        {"sector": "待更新", "ipos": [], "analysis": "等待更多IPO数据以分析板块联动"}
    ]}


@router.get("/market")
def get_market_insights(db: Session = Depends(get_db)):
    """市场洞察 + 资金配置建议（基于数据库）"""
    ipos = _get_all_ipos(db)

    # 按超购倍数分类
    hot = [i for i in ipos if i.margin_ratio and float(i.margin_ratio) >= 100]
    warm = [i for i in ipos if i.margin_ratio and 15 <= float(i.margin_ratio) < 100]
    cold = [i for i in ipos if i.margin_ratio and 0 < float(i.margin_ratio) < 15]

    fund_allocation = []
    for ipo in hot[:2]:
        fund_allocation.append({
            "ipo": ipo.name,
            "code": ipo.code,
            "strategy": "全力融资(乙头)",
            "allocation": 40 // min(len(hot), 2) if hot else 0,
            "margin_ratio": float(ipo.margin_ratio) if ipo.margin_ratio else 0,
        })
    for ipo in warm[:2]:
        fund_allocation.append({
            "ipo": ipo.name,
            "code": ipo.code,
            "strategy": "融资申购(甲尾)",
            "allocation": 20 // min(len(warm), 2) if warm else 0,
            "margin_ratio": float(ipo.margin_ratio) if ipo.margin_ratio else 0,
        })
    for ipo in cold[:1]:
        fund_allocation.append({
            "ipo": ipo.name,
            "code": ipo.code,
            "strategy": "白嫖/现金1手",
            "allocation": 5,
            "margin_ratio": float(ipo.margin_ratio) if ipo.margin_ratio else 0,
        })

    remaining = 100 - sum(item["allocation"] for item in fund_allocation)
    if remaining > 0 or not fund_allocation:
        fund_allocation.append({
            "ipo": "保留现金",
            "code": "",
            "strategy": "等待下批热门新股" if hot else "当前无热门标的，保持观望",
            "allocation": max(remaining, 100) if not fund_allocation else max(remaining, 20),
            "margin_ratio": 0,
        })

    if not hot and not warm and not cold:
        fund_allocation = [
            {"ipo": "待数据更新", "code": "", "strategy": "超额数据公布后再决策", "allocation": 100, "margin_ratio": 0}
        ]

    return {"fund_allocation": fund_allocation}


@router.get("/strategies")
def get_strategies(db: Session = Depends(get_db)):
    """投资策略建议（基于数据库）"""
    ipos = _get_all_ipos(db)
    strategies = []
    for ipo in ipos:
        margin = float(ipo.margin_ratio) if ipo.margin_ratio else 0
        entry_fee = float(ipo.entry_fee) if ipo.entry_fee else 0

        if margin >= 100:
            rating = "全力融资申购"
            risk_level = "中低"
            recommendation = "超购火热，乙头融资参与"
        elif margin >= 15:
            rating = "融资申购"
            risk_level = "中"
            recommendation = "热门标的，甲尾融资参与"
        elif margin > 0:
            rating = "谨慎参与"
            risk_level = "中高"
            recommendation = "超购不足，现金一手或白嫖"
        elif ipo.status == "subscribing":
            rating = "待确认"
            risk_level = "待确认"
            recommendation = "等待超额数据"
        else:
            continue

        strategies.append({
            "ipo_name": ipo.name,
            "ipo_code": ipo.code,
            "rating": rating,
            "heat_tag": ipo.heat_tag or "待确认",
            "risk_level": risk_level,
            "recommendation": recommendation,
            "margin_ratio": margin,
        })

    return strategies[:20]
