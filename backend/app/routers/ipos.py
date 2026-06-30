from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.ipo import IPO
from app.schemas.ipo import IPOCreate, IPODetail, IPOFilter, IPOList, IPOUpdate
from app.services.data_fetcher import data_fetcher  # 仅 /mock 空库兜底

router = APIRouter(prefix="/ipos", tags=["IPOs"])


@router.get("/", response_model=list[IPOList])
def list_ipos(
    status_filter: Optional[str] = Query(None, alias="status"),
    sector: Optional[str] = None,
    heat_tag: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """获取 IPO 列表，支持筛选和分页"""
    query = db.query(IPO)

    if status_filter:
        query = query.filter(IPO.status == status_filter)
    if sector:
        query = query.filter(IPO.sector == sector)
    if heat_tag:
        query = query.filter(IPO.heat_tag == heat_tag)
    if date_from:
        query = query.filter(IPO.subscription_start >= date_from)
    if date_to:
        query = query.filter(IPO.subscription_end <= date_to)

    return query.offset(skip).limit(limit).all()


@router.get("/mock")
def list_mock_ipos(db: Session = Depends(get_db)):
    """获取 IPO 列表（从数据库读取，每日19:00同步更新）"""
    ipos = db.query(IPO).order_by(IPO.updated_at.desc()).all()
    if ipos:
        return ipos
    # 数据库为空时才回退到 mock
    return data_fetcher.get_mock_ipos()


@router.get("/filter", response_model=list[IPOList])
def filter_ipos(filter_params: IPOFilter = Depends(), db: Session = Depends(get_db)):
    """高级筛选 IPO"""
    query = db.query(IPO)

    if filter_params.status:
        query = query.filter(IPO.status == filter_params.status)
    if filter_params.sector:
        query = query.filter(IPO.sector == filter_params.sector)
    if filter_params.heat_tag:
        query = query.filter(IPO.heat_tag == filter_params.heat_tag)
    if filter_params.date_from:
        query = query.filter(IPO.subscription_start >= filter_params.date_from)
    if filter_params.date_to:
        query = query.filter(IPO.subscription_end <= filter_params.date_to)
    if filter_params.min_margin_ratio:
        query = query.filter(IPO.margin_ratio >= filter_params.min_margin_ratio)
    if filter_params.max_margin_ratio:
        query = query.filter(IPO.margin_ratio <= filter_params.max_margin_ratio)

    return query.all()


@router.get("/stats/summary")
def get_ipo_stats(db: Session = Depends(get_db)):
    """获取 IPO 统计摘要"""
    total = db.query(IPO).count()
    subscribing = db.query(IPO).filter(IPO.status == "subscribing").count()
    priced = db.query(IPO).filter(IPO.status == "priced").count()
    listing = db.query(IPO).filter(IPO.status == "listing").count()
    listed = db.query(IPO).filter(IPO.status == "listed").count()

    return {
        "total": total,
        "subscribing": subscribing,
        "priced": priced,
        "listing": listing,
        "listed": listed,
    }


@router.get("/{ipo_id}")
def get_ipo(ipo_id: int, db: Session = Depends(get_db)):
    """获取单个 IPO 详情"""
    ipo = db.query(IPO).filter(IPO.id == ipo_id).first()
    if ipo:
        return ipo
    raise HTTPException(status_code=404, detail="IPO not found")


@router.post("/", response_model=IPODetail, status_code=status.HTTP_201_CREATED)
def create_ipo(ipo_data: IPOCreate, db: Session = Depends(get_db)):
    """创建新股记录"""
    existing = db.query(IPO).filter(IPO.code == ipo_data.code).first()
    if existing:
        raise HTTPException(status_code=400, detail="IPO with this code already exists")

    ipo = IPO(**ipo_data.model_dump())
    db.add(ipo)
    db.commit()
    db.refresh(ipo)
    return ipo


@router.put("/{ipo_id}", response_model=IPODetail)
def update_ipo(ipo_id: int, ipo_data: IPOUpdate, db: Session = Depends(get_db)):
    """更新新股信息"""
    ipo = db.query(IPO).filter(IPO.id == ipo_id).first()
    if not ipo:
        raise HTTPException(status_code=404, detail="IPO not found")

    update_data = ipo_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(ipo, key, value)

    db.commit()
    db.refresh(ipo)
    return ipo


@router.delete("/{ipo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_ipo(ipo_id: int, db: Session = Depends(get_db)):
    """删除新股记录"""
    ipo = db.query(IPO).filter(IPO.id == ipo_id).first()
    if not ipo:
        raise HTTPException(status_code=404, detail="IPO not found")

    db.delete(ipo)
    db.commit()
    return None