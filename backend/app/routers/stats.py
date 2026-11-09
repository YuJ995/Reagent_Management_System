from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import InventoryMovement, Reagent, Stock, Supplier

router = APIRouter(prefix="/stats", tags=["统计图表"])


@router.get("/movement-trend", summary="近N月出入库趋势")
def movement_trend(months: int = 6, db: Session = Depends(get_db)):
    now = datetime.now()
    start = datetime(now.year, now.month, 1) - timedelta(days=months * 31)
    rows = db.query(
        func.date_format(InventoryMovement.move_time, "%Y-%m").label("month"),
        InventoryMovement.move_type,
        func.sum(InventoryMovement.quantity).label("qty"),
    ).filter(InventoryMovement.move_time >= start)\
        .group_by("month", InventoryMovement.move_type).all()
    data: dict[str, dict[str, float]] = {}
    for month, mtype, qty in rows:
        data.setdefault(month, {"in": 0, "out": 0})
        data[month][mtype] = round(qty or 0, 2)
    # 补齐缺失月份
    months_list = []
    cur = datetime(now.year, now.month, 1)
    for _ in range(months):
        months_list.append(cur.strftime("%Y-%m"))
        cur = (cur - timedelta(days=1)).replace(day=1)
    months_list.reverse()
    return {
        "months": months_list,
        "in": [round(data.get(m, {}).get("in", 0), 2) for m in months_list],
        "out": [round(data.get(m, {}).get("out", 0), 2) for m in months_list],
    }


@router.get("/category-dist", summary="试剂分类分布")
def category_dist(db: Session = Depends(get_db)):
    rows = db.query(Reagent.category, func.count(Reagent.id)).group_by(Reagent.category).all()
    return [{"name": name or "未分类", "value": cnt} for name, cnt in rows]


@router.get("/area-dist", summary="库区库存分布")
def area_dist(db: Session = Depends(get_db)):
    rows = db.query(Stock).all()
    agg: dict[str, float] = {}
    for s in rows:
        area = s.reagent.area.name if s.reagent and s.reagent.area else "未分配"
        agg[area] = agg.get(area, 0) + s.quantity
    return [{"name": k, "value": round(v, 2)} for k, v in agg.items()]


@router.get("/manufacturer-dist", summary="厂家试剂数量分布")
def manufacturer_dist(db: Session = Depends(get_db)):
    rows = db.query(Reagent.manufacturer_id, func.count(Reagent.id))\
        .group_by(Reagent.manufacturer_id).all()
    result = []
    for mid, cnt in rows:
        sup = db.get(Supplier, mid)
        result.append({"name": sup.name if sup else "未知", "value": cnt})
    return result


@router.get("/stock-alert", summary="库存预警清单")
def stock_alert(db: Session = Depends(get_db)):
    agg: dict[int, float] = {}
    for s in db.query(Stock).all():
        agg[s.reagent_id] = agg.get(s.reagent_id, 0) + s.quantity
    result = []
    for rid, qty in agg.items():
        r = db.get(Reagent, rid)
        if r and r.min_stock > 0 and qty <= r.min_stock:
            result.append({
                "name": r.name,
                "spec": r.spec,
                "quantity": qty,
                "min_stock": r.min_stock,
                "unit": r.unit,
            })
    result.sort(key=lambda x: x["quantity"] / x["min_stock"])
    return result[:20]
