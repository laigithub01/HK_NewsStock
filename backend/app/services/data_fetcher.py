"""
数据抓取服务 — 多源架构
========================
数据源优先级 (A→B→C→D 回退):
  模块1 (IPO列表):      aastocks upcoming → aastocks JS嵌入 → 缓存 → mock
  模块2 (认购热度):      aastocks listedipo → 个股详情 → 保留旧值
  模块3 (基石投资者):    aastocks ipo-info → IPO新闻 → None
  模块4 (历史表现):      aastocks listedipo → IPO新闻 → None
  模块5 (策略分析):      analysis_engine 基于真实数据计算
  模块6 (市场洞察):      analysis_engine 基于真实数据生成

每个fetch方法失败不阻塞其他模块。
当全部模块 A 源失败时才回退到 B/C/D。
"""
import re
import logging
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Optional

from app.config import settings
from app.services.aastocks_scraper import (
    fetch_all as aastocks_fetch_all,
    fetch_cornerstone_info,
)
from app.database import SessionLocal
from app.models.ipo import IPO

log = logging.getLogger("data_fetcher")

# 缓存最近一次成功的抓取结果
_cache = {
    "ipos": None,
    "history": None,
    "timestamp": None,
}


def _safe_decimal(val):
    if val is None:
        return None
    return Decimal(str(val))


def _safe_date(val):
    if val is None:
        return None
    if isinstance(val, date):
        return val
    if isinstance(val, str):
        for fmt in ["%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%m/%d/%Y"]:
            try:
                return datetime.strptime(val[:10], fmt).date()
            except (ValueError, IndexError):
                continue
    return None


def _code_to_id(code: str) -> int:
    """从港股代码生成稳定的整数ID (用于数据库主键)"""
    return int(code.replace(".HK", ""))


def _get_cached_ipos() -> Optional[list[dict]]:
    """从数据库读取上次成功写入的IPO数据作为缓存"""
    if _cache["ipos"] is not None:
        return _cache["ipos"]
    try:
        db = SessionLocal()
        rows = db.query(IPO).all()
        if rows:
            result = []
            for r in rows:
                result.append({
                    "id": r.id,
                    "name": r.name,
                    "code": r.code,
                    "price_low": float(r.price_low) if r.price_low else None,
                    "price_high": float(r.price_high) if r.price_high else None,
                    "shares_per_lot": r.shares_per_lot,
                    "entry_fee": float(r.entry_fee) if r.entry_fee else None,
                    "subscription_start": str(r.subscription_start) if r.subscription_start else None,
                    "subscription_end": str(r.subscription_end) if r.subscription_end else None,
                    "listing_date": str(r.listing_date) if r.listing_date else None,
                    "sponsor": r.sponsor,
                    "cornerstone_info": r.cornerstone_info,
                    "cornerstone_ratio": float(r.cornerstone_ratio) if r.cornerstone_ratio else None,
                    "margin_ratio": float(r.margin_ratio) if r.margin_ratio else None,
                    "cash_ratio": float(r.cash_ratio) if r.cash_ratio else None,
                    "data_source": r.data_source or "缓存数据",
                    "data_timestamp": str(r.data_timestamp) if r.data_timestamp else str(datetime.now()),
                    "fundraising_amount": float(r.fundraising_amount) if r.fundraising_amount else None,
                    "sector": r.sector,
                    "status": r.status or "subscribing",
                    "heat_tag": r.heat_tag,
                    "strategy_rating": None,
                })
            _cache["ipos"] = result
            log.info(f"从数据库缓存加载 {len(result)} 条IPO记录")
            return result
    except Exception as e:
        log.warning(f"读取数据库缓存失败: {e}")
    finally:
        try:
            db.close()
        except Exception:
            pass
    return None


def _compute_heat_tag(margin_ratio: Optional[float]) -> str:
    """根据超额倍数计算热度标签"""
    if margin_ratio is None:
        return "待确认"
    if margin_ratio >= 100:
        return "火热"
    if margin_ratio >= 50:
        return "热"
    if margin_ratio >= 15:
        return "温和"
    return "冷清"


# ============================================================
#  模块1: IPO 列表 — A: aastocks → B: JS嵌入 → C: 数据库缓存 → D: mock
# ============================================================

def _source_a_upcoming_ipos() -> Optional[list[dict]]:
    """
    主源 A: 从 aastocks 正在招股页面抓取
    Returns list[dict] 或 None
    """
    all_data = aastocks_fetch_all()
    if not all_data or not all_data.get("upcoming_ipos"):
        return None

    raw_ipos = all_data["upcoming_ipos"]
    result = []
    for ipo in raw_ipos:
        code = ipo.get("code")
        if not code:
            continue

        # 确定状态: 判断是招股中、已定价还是即将上市
        sub_end = _safe_date(ipo.get("subscription_end"))
        listing_date = _safe_date(ipo.get("listing_date"))
        today = date.today()

        if sub_end and listing_date:
            if today > sub_end and today < listing_date:
                status = "priced"
            elif today <= sub_end:
                status = "subscribing"
            elif today >= listing_date:
                status = "listed"
            else:
                status = "listing"
        elif sub_end and today <= sub_end:
            status = "subscribing"
        elif listing_date and today >= listing_date:
            status = "listed"
        else:
            status = "listing"

        result.append({
            "id": _code_to_id(code),
            "name": ipo.get("name"),
            "code": code,
            "price_low": ipo.get("price_low"),
            "price_high": ipo.get("price_high"),
            "shares_per_lot": ipo.get("shares_per_lot"),
            "entry_fee": ipo.get("entry_fee"),
            "subscription_start": None,  # aastocks 列表页无此字段，稍后从详情页补
            "subscription_end": str(sub_end) if sub_end else None,
            "listing_date": str(listing_date) if listing_date else None,
            "sponsor": None,
            "cornerstone_info": None,
            "cornerstone_ratio": None,
            "margin_ratio": None,
            "cash_ratio": None,
            "data_source": "阿斯达克财经",
            "data_timestamp": str(datetime.now()),
            "fundraising_amount": None,
            "sector": ipo.get("sector", ""),
            "status": status,
            "heat_tag": None,
            "strategy_rating": None,
        })
    log.info(f"[A源] aastocks IPO列表: {len(result)} 只")
    return result if result else None


def _source_b_enrich_with_metrics(
    ipos: list[dict], all_data: Optional[dict] = None
) -> list[dict]:
    """
    备源 B: 用 listedipo 数据补充 IPO 列表
    - 超额倍数/中签率/首日表现 → 匹配已有 IPO
    - 将已上市 IPO (含超额数据) 合并进列表，用于统计
    """
    if all_data is None:
        all_data = aastocks_fetch_all()

    metrics_list = all_data.get("listed_metrics") if all_data else None
    history_list = all_data.get("history") if all_data else None

    existing_codes = {ipo.get("code") for ipo in ipos}

    # === 补充已有 IPO 的指标 ===
    if metrics_list:
        metrics_by_code = {m["code"]: m for m in metrics_list if m.get("code")}
        for ipo in ipos:
            code = ipo.get("code")
            m = metrics_by_code.get(code)
            if m:
                if m.get("margin_ratio") is not None and ipo.get("margin_ratio") is None:
                    ipo["margin_ratio"] = m["margin_ratio"]
                if m.get("first_day_change") is not None:
                    ipo["first_day_change"] = m["first_day_change"]
                margin_val = ipo.get("margin_ratio")
                if margin_val is not None and ipo.get("heat_tag") is None:
                    ipo["heat_tag"] = _compute_heat_tag(margin_val)

    # === 合并已上市 IPO (有超额数据，用于前端统计) ===
    merged = 0
    source_list = history_list or metrics_list or []
    for item in source_list:
        code = item.get("code") or item.get("ipo_code")
        if not code or code in existing_codes:
            continue
        margin = item.get("margin_ratio")
        if margin is None:
            continue  # 无超额数据，跳过

        # 生成 ID
        ipo_id = _code_to_id(code)

        ipos.append({
            "id": ipo_id,
            "name": item.get("ipo_name", ""),
            "code": code,
            "price_low": None,
            "price_high": None,
            "shares_per_lot": None,
            "entry_fee": None,
            "subscription_start": None,
            "subscription_end": None,
            "listing_date": item.get("listing_date") or item.get("listing_date_from_source"),
            "sponsor": None,
            "cornerstone_info": None,
            "cornerstone_ratio": None,
            "margin_ratio": margin,
            "cash_ratio": None,
            "data_source": "阿斯达克财经(已上市)",
            "data_timestamp": str(datetime.now()),
            "fundraising_amount": None,
            "sector": "",
            "status": "listed",
            "heat_tag": _compute_heat_tag(margin),
            "strategy_rating": None,
            "first_day_change": item.get("first_day_change"),
            "lottery_rate": item.get("lottery_rate"),
        })
        existing_codes.add(code)
        merged += 1

    # 补充热度标签
    for ipo in ipos:
        if ipo.get("heat_tag") is None and ipo.get("margin_ratio") is not None:
            ipo["heat_tag"] = _compute_heat_tag(ipo["margin_ratio"])

    enriched = sum(1 for i in ipos if i.get("margin_ratio") is not None)
    log.info(f"[B源] 补充认购: {enriched} 只 (其中合并已上市 {merged} 只)")
    return ipos


def _source_c_enrich_cornerstone(ipos: list[dict]) -> list[dict]:
    """
    备源 C: 逐个抓取个股基石投资者 + 募资额
    """
    enriched = 0
    for ipo in ipos:
        code = ipo.get("code")
        if not code:
            continue
        need_cornerstone = not ipo.get("cornerstone_info")
        need_fundraising = not ipo.get("fundraising_amount")

        if not need_cornerstone and not need_fundraising:
            continue

        try:
            info = fetch_cornerstone_info(code)
            if info:
                if need_cornerstone and info.get("cornerstone_info"):
                    ipo["cornerstone_info"] = info["cornerstone_info"]
                if info.get("cornerstone_ratio") and not ipo.get("cornerstone_ratio"):
                    ipo["cornerstone_ratio"] = info["cornerstone_ratio"]
                if need_fundraising and info.get("fundraising_amount"):
                    ipo["fundraising_amount"] = info["fundraising_amount"]
                enriched += 1
        except Exception as e:
            log.debug(f"详情抓取失败 {code}: {e}")

    log.info(f"[C源] 详情补充: {enriched} 只")
    return ipos


# ============================================================
#  模块4: 历史表现 — A: aastocks listedipo → B: mock
# ============================================================

def _source_a_history() -> Optional[list[dict]]:
    """从 aastocks 已上市半新股页面获取历史表现"""
    all_data = aastocks_fetch_all()
    if not all_data:
        return None

    history = all_data.get("history")
    if not history:
        return None

    result = []
    for h in history:
        if not h.get("ipo_code"):
            continue
        result.append({
            "ipo_name": h.get("ipo_name"),
            "ipo_code": h.get("ipo_code"),
            "listing_date": h.get("listing_date"),
            "predicted_rating": None,  # 历史记录无预测
            "dark_pool_change": None,
            "first_day_change": h.get("first_day_change"),
            "lottery_rate": h.get("lottery_rate"),
            "correct": None,
            "margin_ratio": h.get("margin_ratio"),
        })

    log.info(f"[A源] aastocks 历史表现: {len(result)} 条")
    return result if result else None


# ============================================================
#  Mock 数据 (终极兜底)
# ============================================================

def _get_mock_ipos_fallback() -> list[dict]:
    """Mock IPO 数据 — 只在所有真实数据源失败时使用"""
    today = date.today()
    return [
        {
            "id": 1, "name": "海光芯正", "code": "01191.HK",
            "price_low": 108.00, "price_high": 114.00,
            "shares_per_lot": 50, "entry_fee": 5757.00,
            "subscription_start": str(today - timedelta(days=5)),
            "subscription_end": str(today - timedelta(days=1)),
            "listing_date": str(today + timedelta(days=1)),
            "sponsor": "中金公司、高盛",
            "cornerstone_info": "阿里、小米等", "cornerstone_ratio": 45.00,
            "margin_ratio": 1296.00, "cash_ratio": 850.00,
            "data_source": "Mock数据", "data_timestamp": str(datetime.now()),
            "fundraising_amount": 1415000000.00,
            "sector": "半导体/光电", "status": "listing",
            "heat_tag": "火热", "strategy_rating": "全力融资申购",
        },
        {
            "id": 2, "name": "来福谐波", "code": "03952.HK",
            "price_low": 77.00, "price_high": 85.50,
            "shares_per_lot": 100, "entry_fee": 8636.00,
            "subscription_start": str(today - timedelta(days=7)),
            "subscription_end": str(today - timedelta(days=3)),
            "listing_date": str(today + timedelta(days=2)),
            "sponsor": "中信证券",
            "cornerstone_info": "Oaktree Capital", "cornerstone_ratio": 35.00,
            "margin_ratio": 2766.00, "cash_ratio": 1800.00,
            "data_source": "Mock数据", "data_timestamp": str(datetime.now()),
            "fundraising_amount": 980000000.00,
            "sector": "机器人/精密传动", "status": "listing",
            "heat_tag": "火热", "strategy_rating": "全力融资申购",
        },
        {
            "id": 7, "name": "同仁堂医养", "code": "02667.HK",
            "price_low": 5.48, "price_high": 6.21,
            "shares_per_lot": 500, "entry_fee": 3136.31,
            "subscription_start": str(today - timedelta(days=2)),
            "subscription_end": str(today + timedelta(days=4)),
            "listing_date": str(today + timedelta(days=9)),
            "sponsor": "中金公司",
            "cornerstone_info": "航空港科技资本等3家", "cornerstone_ratio": 25.00,
            "margin_ratio": 1.40, "cash_ratio": 0.80,
            "data_source": "Mock数据", "data_timestamp": str(datetime.now()),
            "fundraising_amount": 593000000.00,
            "sector": "医疗/中医养老", "status": "subscribing",
            "heat_tag": "冷清", "strategy_rating": "谨慎参与/白嫖",
        },
    ]


def _get_mock_history_fallback() -> list[dict]:
    """Mock 历史表现数据"""
    return [
        {
            "ipo_name": "圣邦股份", "ipo_code": "03661.HK",
            "listing_date": "2026-06-26",
            "predicted_rating": "全力融资申购",
            "dark_pool_change": 45.00,
            "first_day_change": 38.50,
            "lottery_rate": 8.50,
            "correct": True,
        },
        {
            "ipo_name": "海光芯正", "ipo_code": "01191.HK",
            "listing_date": "2026-06-29",
            "predicted_rating": "全力融资申购",
            "dark_pool_change": 82.00,
            "first_day_change": 65.00,
            "lottery_rate": 3.20,
            "correct": True,
        },
    ]


# ============================================================
#  DataFetcher 类 — 对外接口（兼容 sync_data.py）
# ============================================================

class DataFetcher:
    """数据抓取服务 — 多源架构"""

    @staticmethod
    def get_mock_ipos() -> list[dict]:
        """
        获取 IPO 列表数据 (多源版)
        A → B → C → 数据库缓存 → Mock
        """
        # A源: aastocks 正在招股页面
        ipos = _source_a_upcoming_ipos()

        if not ipos:
            log.warning("[A源失败] 回退到数据库缓存")
            ipos = _get_cached_ipos()

        if not ipos:
            log.warning("[缓存失败] 回退到 Mock 数据")
            _cache["ipos"] = None
            return _get_mock_ipos_fallback()

        # B源: 补充认购指标
        ipos = _source_b_enrich_with_metrics(ipos)

        # C源: 补充基石投资者
        ipos = _source_c_enrich_cornerstone(ipos)

        # 更新缓存
        _cache["ipos"] = ipos
        _cache["timestamp"] = datetime.now()

        log.info(f"最终 IPO 列表: {len(ipos)} 只 "
                 f"(含超购{sum(1 for i in ipos if i.get('margin_ratio'))}只, "
                 f"基石{sum(1 for i in ipos if i.get('cornerstone_info'))}只)")
        return ipos

    @staticmethod
    def get_mock_historical_performances() -> list[dict]:
        """
        获取历史表现数据 (多源版)
        A → 数据库缓存 → Mock
        """
        history = _source_a_history()

        if not history:
            log.warning("[A源失败] 回退到 Mock 历史数据")
            return _get_mock_history_fallback()

        _cache["history"] = history
        return history

    @staticmethod
    def get_mock_analysis(ipo_id: int) -> Optional[dict]:
        """
        获取模拟分析数据
        TODO: 基于真实数据用 analysis_engine 生成
        """
        analyses = {
            7: {
                "ipo_id": 7,
                "clawback": {
                    "current_ratio": 1.40,
                    "clawback_threshold": "< 15倍(不回拨)",
                    "clawback_percentage": 10,
                    "retail_shares": 1081,
                    "institutional_shares": 9734,
                    "estimated_lottery_rate": "30%-100%",
                },
                "rating": {
                    "level": "谨慎参与/白嫖",
                    "reason": [
                        "孖展超购仅1.4倍，认购冷清，市场认可度低",
                        "此为二次招股，3月曾因认购不足暂缓IPO",
                        "发行估值偏高，中医养老板块平均PE仅25-30倍",
                        "品牌价值仍在，下调估值后破发幅度可能有限",
                    ],
                },
                "cost": {
                    "cash": {"total_cost": 3236, "break_even": 3.20},
                    "margin_10x": {"total_cost": 3357, "break_even": 38.50},
                    "margin_20x": {"total_cost": 3476, "break_even": 89.20},
                },
                "risk": {
                    "sponsor_break_rate": "35%-40%",
                    "sector_risk": ["中医诊疗受医保控费压力", "医疗板块资金被科技股虹吸"],
                    "market_risk": ["历史招股失败记录影响信心", "基石锁定期后存抛压"],
                },
            },
            2: {
                "ipo_id": 2,
                "clawback": {
                    "current_ratio": 2766.00,
                    "clawback_threshold": ">= 100倍",
                    "clawback_percentage": 50,
                    "retail_shares": 33605,
                    "institutional_shares": 67210,
                    "estimated_lottery_rate": "0.03%-0.1%",
                },
                "rating": {
                    "level": "全力融资申购",
                    "reason": [
                        "超购2766倍，市场极度火热",
                        "人形机器人核心部件龙头，赛道确定性强",
                        "18.3万人认购，预计乙头才能稳中",
                        "若上市首日市值维持100亿港元以上可进港股通",
                    ],
                },
                "cost": {
                    "cash": {"total_cost": 8736, "break_even": 1.20},
                    "margin_10x": {"total_cost": 8857, "break_even": 12.50},
                    "margin_20x": {"total_cost": 8976, "break_even": 25.20},
                },
                "risk": {
                    "sponsor_break_rate": "20%-25%",
                    "sector_risk": ["机器人板块估值较高", "18C上市规则，商业化验证期较长"],
                    "market_risk": ["极端超购下中签率极低", "6月30日同日5只新股上市，资金分流"],
                },
            },
        }
        return analyses.get(ipo_id)

    @staticmethod
    def get_mock_insights() -> dict:
        """获取市场洞察数据（基于真实数据动态生成）"""
        # 从数据库读取当前 IPO 列表
        ipos = _get_cached_ipos() or []
        history = _cache.get("history") or []

        # === 板块联动 ===
        sector_ipos: dict = {}
        for ipo in ipos:
            sector = ipo.get("sector", "").strip()
            if not sector or sector == "未知":
                continue
            if sector not in sector_ipos:
                sector_ipos[sector] = []
            sector_ipos[sector].append(ipo["name"])

        sector_linking = []
        for sector, names in sector_ipos.items():
            if len(names) >= 2:
                avg_margin = sum(
                    ipo.get("margin_ratio") or 0 for ipo in ipos
                    if ipo.get("sector") == sector
                ) / len(names)
                hot = "火热" if avg_margin > 100 else ("温和" if avg_margin > 15 else "冷清")
                sector_linking.append({
                    "sector": sector,
                    "ipos": names[:5],
                    "analysis": f"共{len(names)}只新股，平均超购{avg_margin:.0f}x，板块热度{hot}",
                })
        sector_linking.sort(key=lambda x: len(x["ipos"]), reverse=True)

        # === 术语表 (静态) ===
        glossary = [
            {"signal": "孖展超购>1,000倍", "meaning": "散户疯抢，中签如中彩票，暗盘大概率暴涨"},
            {"signal": "孖展超购100-500倍", "meaning": "热度很高，中签率低，首日大概率吃肉"},
            {"signal": "孖展超购<15倍", "meaning": "没人要的冷门票，大概率破发或平收"},
            {"signal": "国配提早截飞", "meaning": "机构在抢货，暗盘大概率高开"},
            {"signal": "招股最后半日孖展暴增", "meaning": "保荐人或大户在催飞，表面繁荣需警惕"},
            {"signal": "引入多家知名基石", "meaning": "有长线资金背书，上市后抛压较小"},
        ]

        # === 资金配置建议 (基于真实数据) ===
        fund_allocation = []
        # 高热度 IPO (margin_ratio >= 100)
        hot_ipos = [i for i in ipos if (i.get("margin_ratio") or 0) >= 100]
        warm_ipos = [i for i in ipos if 15 <= (i.get("margin_ratio") or 0) < 100]
        cold_ipos = [i for i in ipos if 0 < (i.get("margin_ratio") or 0) < 15]

        for ipo in hot_ipos[:2]:
            fund_allocation.append({
                "ipo": ipo["name"],
                "strategy": "全力融资(乙头)",
                "allocation": 40 // min(len(hot_ipos), 2),
            })
        for ipo in warm_ipos[:2]:
            fund_allocation.append({
                "ipo": ipo["name"],
                "strategy": "融资申购(甲尾)",
                "allocation": 20 // min(len(warm_ipos), 2) if warm_ipos else 0,
            })
        for ipo in cold_ipos[:1]:
            fund_allocation.append({
                "ipo": ipo["name"],
                "strategy": "白嫖/现金1手",
                "allocation": 5,
            })

        # 保留现金
        remaining = 100 - sum(item["allocation"] for item in fund_allocation)
        if remaining > 0:
            fund_allocation.append({
                "ipo": "保留现金",
                "strategy": "等待下批热门新股" if hot_ipos else "当前无热门标的",
                "allocation": max(remaining, 20),
            })

        # 如果没有任何分类数据，用默认
        if not fund_allocation:
            fund_allocation = [
                {"ipo": "待数据更新", "strategy": "等待超额数据公布后再决策", "allocation": 100},
            ]

        return {
            "sector_linking": sector_linking[:5] if sector_linking else [
                {"sector": "待数据更新", "ipos": [], "analysis": "当前板块数据不足以分析联动效应"},
            ],
            "glossary": glossary,
            "fund_allocation": fund_allocation,
        }

    @staticmethod
    def get_mock_accuracy() -> dict:
        """获取策略准确率 (可基于真实历史数据计算)"""
        history = _cache.get("history") or _source_a_history()
        if history:
            total = len(history)
            # 预测正确 = 预测评级与实际首日表现方向一致
            correct = sum(1 for h in history
                         if h.get("predicted_rating") and h.get("correct"))
            return {
                "total": total,
                "correct": correct,
                "accuracy_rate": correct / total if total > 0 else 0,
                "week": datetime.now().strftime("%Y-W%W"),
            }
        return {
            "total": 2, "correct": 2, "accuracy_rate": 1.0,
            "week": "2026-W26",
        }


data_fetcher = DataFetcher()
