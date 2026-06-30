#!/usr/bin/env python3
"""
HK_NewsStock 每日数据同步脚本
每天 19:00 由 systemd timer 触发
将 mock 数据写入 SQLite 数据库，更新 IPO 列表和分析数据
"""

import sys
import os
import logging
from datetime import datetime, date
from decimal import Decimal

# 添加 backend 到 Python path
sys.path.insert(0, "/home/admin/HK_NewsStock/backend")

from app.database import SessionLocal, engine, Base
from app.models.ipo import IPO
from app.models.analysis import IPOAnalysis
from app.models.history import HistoricalPerformance, StrategyAccuracy
from app.services.data_fetcher import data_fetcher

# 日志配置
LOG_FILE = "/home/admin/HK_NewsStock/backend/sync.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%m-%d %H:%M:%S",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger("hkipo-sync")

def safe_decimal(val):
    """安全转换为 Decimal"""
    if val is None:
        return None
    return Decimal(str(val))

def safe_date(val):
    """安全解析日期字符串为 date 对象，兼容多种格式"""
    if val is None:
        return None
    if isinstance(val, date):
        return val
    if isinstance(val, str):
        # 尝试多种日期格式
        for fmt in ["%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%m/%d/%Y"]:
            try:
                return datetime.strptime(val[:10], fmt).date()
            except (ValueError, IndexError):
                continue
        return None
    return None

def sync_ipos():
    """同步 IPO 列表数据到数据库"""
    log.info("开始同步 IPO 数据...")
    mock_data = data_fetcher.get_mock_ipos()
    
    db = SessionLocal()
    try:
        upserted = 0
        for item in mock_data:
            existing = db.query(IPO).filter(IPO.code == item["code"]).first()
            
            if existing:
                # 更新
                existing.name = item.get("name")
                existing.price_low = safe_decimal(item.get("price_low"))
                existing.price_high = safe_decimal(item.get("price_high"))
                existing.shares_per_lot = item.get("shares_per_lot")
                existing.entry_fee = safe_decimal(item.get("entry_fee"))
                existing.subscription_start = safe_date(item.get("subscription_start"))
                existing.subscription_end = safe_date(item.get("subscription_end"))
                existing.listing_date = safe_date(item.get("listing_date"))
                existing.sponsor = item.get("sponsor")
                existing.cornerstone_info = item.get("cornerstone_info")
                existing.cornerstone_ratio = safe_decimal(item.get("cornerstone_ratio"))
                existing.margin_ratio = safe_decimal(item.get("margin_ratio"))
                existing.cash_ratio = safe_decimal(item.get("cash_ratio"))
                existing.data_source = item.get("data_source")
                existing.data_timestamp = datetime.now()
                existing.fundraising_amount = safe_decimal(item.get("fundraising_amount"))
                existing.sector = item.get("sector")
                existing.status = item.get("status", "subscribing")
                existing.heat_tag = item.get("heat_tag")
                existing.updated_at = datetime.now()
                log.info(f"  更新: {existing.name} ({existing.code})")
            else:
                # 新增
                ipo = IPO(
                    name=item.get("name"),
                    code=item.get("code"),
                    price_low=safe_decimal(item.get("price_low")),
                    price_high=safe_decimal(item.get("price_high")),
                    shares_per_lot=item.get("shares_per_lot"),
                    entry_fee=safe_decimal(item.get("entry_fee")),
                    subscription_start=safe_date(item.get("subscription_start")),
                    subscription_end=safe_date(item.get("subscription_end")),
                    listing_date=safe_date(item.get("listing_date")),
                    sponsor=item.get("sponsor"),
                    cornerstone_info=item.get("cornerstone_info"),
                    cornerstone_ratio=safe_decimal(item.get("cornerstone_ratio")),
                    margin_ratio=safe_decimal(item.get("margin_ratio")),
                    cash_ratio=safe_decimal(item.get("cash_ratio")),
                    data_source=item.get("data_source"),
                    data_timestamp=datetime.now(),
                    fundraising_amount=safe_decimal(item.get("fundraising_amount")),
                    sector=item.get("sector"),
                    status=item.get("status", "subscribing"),
                    heat_tag=item.get("heat_tag"),
                )
                db.add(ipo)
                log.info(f"  新增: {ipo.name} ({ipo.code})")
            
            upserted += 1
        
        db.commit()
        log.info(f"IPO 同步完成: {upserted} 条记录")
    except Exception as e:
        db.rollback()
        log.error(f"IPO 同步失败: {e}")
        raise
    finally:
        db.close()

def sync_history():
    """同步历史表现数据"""
    log.info("开始同步历史表现数据...")
    mock_history = data_fetcher.get_mock_historical_performances()
    
    db = SessionLocal()
    try:
        count = 0
        for item in mock_history:
            existing = db.query(HistoricalPerformance).filter(
                HistoricalPerformance.code == item.get("ipo_code")
            ).first()
            if not existing:
                perf = HistoricalPerformance(
                    name=item.get("ipo_name"),
                    code=item.get("ipo_code"),
                    listing_date=safe_date(item.get("listing_date")),
                    offer_price=Decimal("0"),  # mock 数据无发行价
                    first_day_change=safe_decimal(item.get("first_day_change")),
                )
                db.add(perf)
                count += 1
        db.commit()
        log.info(f"历史表现同步完成: {count} 条新增")
    except Exception as e:
        db.rollback()
        log.error(f"历史表现同步失败: {e}")
    finally:
        db.close()

def main():
    """主入口"""
    start_time = datetime.now()
    log.info("=" * 50)
    log.info("HK_NewsStock 每日数据同步开始")
    log.info(f"数据库: {os.path.join('/home/admin/HK_NewsStock/backend', 'hkipo.db')}")
    
    # 确保表存在
    Base.metadata.create_all(bind=engine)
    
    try:
        sync_ipos()
        sync_history()
        log.info("全部同步完成 ✓")
    except Exception as e:
        log.error(f"同步过程出错: {e}")
        sys.exit(1)
    finally:
        elapsed = (datetime.now() - start_time).total_seconds()
        log.info(f"总耗时: {elapsed:.1f}s")
        log.info("=" * 50)

if __name__ == "__main__":
    main()
