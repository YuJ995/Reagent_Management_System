import io
from datetime import date, datetime, timedelta
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..deps import enforce_module_permission, get_current_user
from ..models import InventoryMovement, InventoryOrder, InventoryOrderItem, PurchaseOrder, Reagent, Stock, Supplier, User
from ..schemas import (
    MovementOut,
    OrderItemIn,
    StockInCreate,
    StockInOrderCreate,
    StockOutCreate,
    StockOutOrderCreate,
    StockReturnOrderCreate,
)
from .purchase_orders import apply_inbound

router = APIRouter(prefix="/inventory", tags=["出入库与库存"], dependencies=[Depends(enforce_module_permission)])


def _calc_expiry(production_date: str, shelf_life: int, unit: str) -> str:
    """根据生产日期 + 保质期计算有效期至(YYYY-MM-DD)"""
    if not production_date or shelf_life <= 0:
        return ""
    try:
        prod = datetime.strptime(production_date, "%Y-%m-%d")
    except ValueError:
        return ""
    factor = {"年": 365, "月": 30, "天": 1}.get(unit, 1)
    return (prod + timedelta(days=shelf_life * factor)).strftime("%Y-%m-%d")


def _movement_out(m: InventoryMovement) -> MovementOut:
    out = MovementOut.model_validate(m)
    out.reagent_name = m.reagent.name if m.reagent else ""
    out.reagent_spec = m.reagent.spec if m.reagent else ""
    out.supplier_name = m.supplier.name if m.supplier else ""
    out.operator_name = m.operator.real_name or m.operator.username if m.operator else ""
    return out


@router.post("/in", response_model=MovementOut, summary="入库登记")
def stock_in(body: StockInCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    reagent = db.get(Reagent, body.reagent_id)
    if not reagent:
        raise HTTPException(status_code=404, detail="试剂不存在")
    if body.supplier_id and not db.get(Supplier, body.supplier_id):
        raise HTTPException(status_code=400, detail="来源厂家不存在")
    stock = db.query(Stock).filter(
        Stock.reagent_id == body.reagent_id, Stock.batch_no == body.batch_no
    ).first()
    if not stock:
        stock = Stock(reagent_id=body.reagent_id, batch_no=body.batch_no, quantity=0)
        db.add(stock)
    stock.quantity += body.quantity
    # 未填有效期时，按生产日期 + 试剂保质期自动计算有效期至
    expiry = body.expiry_date or _calc_expiry(body.production_date, reagent.shelf_life, reagent.shelf_life_unit)
    if body.production_date:
        stock.production_date = body.production_date
    if expiry:
        stock.expiry_date = expiry
    m = InventoryMovement(
        reagent_id=body.reagent_id, move_type="in", quantity=body.quantity,
        unit_price=body.unit_price, supplier_id=body.supplier_id,
        use_dept="", batch_no=body.batch_no,
        production_date=body.production_date, expiry_date=expiry,
        operator_id=user.id, remark=body.remark,
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    return _movement_out(m)


@router.post("/out", response_model=MovementOut, summary="出库登记")
def stock_out(body: StockOutCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    reagent = db.get(Reagent, body.reagent_id)
    if not reagent:
        raise HTTPException(status_code=404, detail="试剂不存在")
    # 按批号关联库存并扣减
    stock = db.query(Stock).filter(
        Stock.reagent_id == body.reagent_id, Stock.batch_no == body.batch_no
    ).first()
    current = stock.quantity if stock else 0
    if current < body.quantity:
        raise HTTPException(
            status_code=400,
            detail=f"批次「{body.batch_no or '未填写批号'}」库存不足，当前库存 {current} {reagent.unit}",
        )
    stock.quantity = current - body.quantity
    m = InventoryMovement(
        reagent_id=body.reagent_id, move_type="out", quantity=body.quantity,
        unit_price=0, supplier_id=None, use_dept=body.use_dept, batch_no=body.batch_no,
        production_date="", expiry_date="",
        operator_id=user.id, remark=body.remark,
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    return _movement_out(m)


@router.get("/movements", response_model=list[MovementOut], summary="出入库记录")
def list_movements(move_type: str = "", reagent_id: int | None = None,
                   start: str = "", end: str = "", keyword: str = "",
                   db: Session = Depends(get_db)):
    q = db.query(InventoryMovement).options(
        joinedload(InventoryMovement.reagent), joinedload(InventoryMovement.supplier),
        joinedload(InventoryMovement.operator),
    )
    if move_type in ("in", "out", "return"):
        q = q.filter(InventoryMovement.move_type == move_type)
    if reagent_id:
        q = q.filter(InventoryMovement.reagent_id == reagent_id)
    if start:
        q = q.filter(InventoryMovement.move_time >= datetime.fromisoformat(start))
    if end:
        q = q.filter(InventoryMovement.move_time <= datetime.fromisoformat(end))
    if keyword:
        like = f"%{keyword}%"
        q = q.filter(or_(InventoryMovement.use_dept.like(like), InventoryMovement.remark.like(like),
                         InventoryMovement.reagent.has(Reagent.name.like(like))))
    return [_movement_out(m) for m in q.order_by(InventoryMovement.move_time.desc(), InventoryMovement.id.desc()).limit(2000).all()]


@router.get("/stock", response_model=list[dict], summary="库存列表(按试剂聚合，含批次明细与预警)")
def list_stock(db: Session = Depends(get_db)):
    # 只统计有库存的批号，数量为 0 的批号不显示
    rows = db.query(Stock).filter(Stock.quantity > 0).options(
        joinedload(Stock.reagent).joinedload(Reagent.area),
        joinedload(Stock.reagent).joinedload(Reagent.manufacturer),
    ).order_by(Stock.reagent_id).all()
    # 每个批号最近一次入库时间
    in_times = db.query(
        InventoryMovement.reagent_id, InventoryMovement.batch_no,
        func.max(InventoryMovement.move_time).label("last_in"),
    ).filter(InventoryMovement.move_type == "in").group_by(
        InventoryMovement.reagent_id, InventoryMovement.batch_no
    ).all()
    in_map = {(r, b): t for r, b, t in in_times}
    by_reagent: dict[int, dict] = {}
    for s in rows:
        r = s.reagent
        if not r:
            continue
        item = by_reagent.get(r.id)
        if item is None:
            item = {
                "id": s.id,
                "reagent_id": r.id,
                "reagent_name": r.name,
                "reagent_spec": r.spec,
                "unit": r.unit,
                "category": r.category,
                "quantity": 0.0,
                "min_stock": r.min_stock,
                "alert": False,
                "area_name": r.area.name if r.area else "",
                "storage_env": r.storage_env,
                "manufacturer_name": r.manufacturer.name if r.manufacturer else "",
                "is_medical": r.is_medical,
                "updated_at": s.updated_at,
                "batches": [],
            }
            by_reagent[r.id] = item
        item["quantity"] += s.quantity
        last_in = in_map.get((s.reagent_id, s.batch_no))
        item["batches"].append({
            "batch_no": s.batch_no,
            "production_date": s.production_date,
            "expiry_date": s.expiry_date,
            "quantity": s.quantity,
            "in_time": last_in.strftime("%Y-%m-%d %H:%M") if last_in else "",
        })
    result = list(by_reagent.values())
    for item in result:
        item["quantity"] = round(item["quantity"], 2)
        item["alert"] = item["quantity"] <= item["min_stock"] if item["min_stock"] > 0 else False
        item["batches"].sort(key=lambda b: b["expiry_date"] or "")
    result.sort(key=lambda x: (x["alert"], -x["quantity"]))
    return result


@router.get("/batches", summary="试剂批次库存明细")
def reagent_batches(reagent_id: int, db: Session = Depends(get_db)):
    rows = db.query(Stock).filter(
        Stock.reagent_id == reagent_id, Stock.quantity > 0
    ).order_by(Stock.expiry_date, Stock.batch_no).all()
    return [
        {
            "batch_no": s.batch_no,
            "production_date": s.production_date,
            "expiry_date": s.expiry_date,
            "quantity": s.quantity,
        }
        for s in rows
    ]


@router.get("/expiry-alert", summary="有效期预警批次(剩余天数小于该试剂预警天数的批号)")
def expiry_alert(db: Session = Depends(get_db)):
    today = date.today()
    rows = db.query(Stock).filter(Stock.quantity > 0).options(joinedload(Stock.reagent)).all()
    result = []
    for s in rows:
        r = s.reagent
        if not r or not s.expiry_date or r.expiry_alert_days <= 0:
            continue
        try:
            remaining = (datetime.strptime(s.expiry_date, "%Y-%m-%d").date() - today).days
        except ValueError:
            continue
        # 只显示符合预警期的批号（剩余天数 < 设置的预警天数，含已过期批次）
        if remaining < r.expiry_alert_days:
            result.append({
                "reagent_id": r.id,
                "reagent_name": r.name,
                "reagent_spec": r.spec,
                "unit": r.unit,
                "batch_no": s.batch_no,
                "expiry_date": s.expiry_date,
                "remaining_days": remaining,
                "quantity": s.quantity,
                "alert_days": r.expiry_alert_days,
            })
    result.sort(key=lambda x: x["remaining_days"])
    return result


@router.get("/overview", summary="库存/出入库汇总")
def overview(db: Session = Depends(get_db)):
    stocks = db.query(Stock).all()
    now = datetime.now()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    in_total = db.query(InventoryMovement).filter(
        InventoryMovement.move_type == "in", InventoryMovement.move_time >= month_start).count()
    out_total = db.query(InventoryMovement).filter(
        InventoryMovement.move_type == "out", InventoryMovement.move_time >= month_start).count()
    alert_count = 0
    total_qty = 0.0
    for s in stocks:
        total_qty += s.quantity
        if s.reagent and s.reagent.min_stock > 0 and s.quantity <= s.reagent.min_stock:
            alert_count += 1
    return {
        "reagent_count": db.query(func.count(Reagent.id)).scalar() or 0,
        "total_quantity": round(total_qty, 2),
        "alert_count": alert_count,
        "month_in_count": in_total,
        "month_out_count": out_total,
    }


# ---------- 出入库单据（一单多试剂、同一试剂多批号） ----------

def _gen_order_no(db: Session, move_type: str) -> str:
    """生成单号：IN/OUT/RT + yyyymmdd + 3位当日流水号"""
    prefix = {"in": "IN", "out": "OUT", "return": "RT"}.get(move_type, "IN")
    today = datetime.now().strftime("%Y%m%d")
    last = db.query(InventoryOrder).filter(
        InventoryOrder.order_no.like(f"{prefix}{today}%")
    ).order_by(InventoryOrder.order_no.desc()).first()
    seq = 1
    if last:
        try:
            seq = int(last.order_no[-3:]) + 1
        except ValueError:
            seq = 1
    return f"{prefix}{today}{seq:03d}"


def _order_out(o: InventoryOrder) -> dict:
    return {
        "id": o.id,
        "order_no": o.order_no,
        "move_type": o.move_type,
        "supplier_id": o.supplier_id,
        "supplier_name": o.supplier.name if o.supplier else "",
        "purchase_order_id": o.purchase_order_id,
        "purchase_order_no": o.purchase_order.order_no if o.purchase_order else "",
        "use_dept": o.use_dept,
        "receiver": o.receiver,
        "return_date": o.return_date,
        "return_dest": o.return_dest,
        "total_quantity": o.total_quantity,
        "total_amount": o.total_amount,
        "operator_name": o.operator.real_name or o.operator.username if o.operator else "",
        "remark": o.remark,
        "created_at": o.created_at,
        "item_count": len(o.items),
        "items": [
            {
                "reagent_id": i.reagent_id,
                "reagent_name": i.reagent.name if i.reagent else "",
                "reagent_spec": i.reagent.spec if i.reagent else "",
                "unit": i.reagent.unit if i.reagent else "",
                "supplier_id": i.supplier_id,
                "supplier_name": i.supplier.name if i.supplier else "",
                "batch_no": i.batch_no,
                "production_date": i.production_date,
                "expiry_date": i.expiry_date,
                "quantity": i.quantity,
                "unit_price": i.unit_price,
                "amount": i.amount,
                "remark": i.remark,
            }
            for i in o.items
        ],
    }


@router.post("/orders/in", summary="入库单（一单多试剂、同一试剂多批号，可关联采购订单）")
def stock_in_order(body: StockInOrderCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    # 无采购不入库：入库必须关联采购订单
    if not body.purchase_order_id:
        raise HTTPException(status_code=400, detail="没有采购订单不能入库，请先选择要入库的采购订单")
    po = db.get(PurchaseOrder, body.purchase_order_id)
    if not po:
        raise HTTPException(status_code=404, detail="采购订单不存在")
    order = InventoryOrder(
        order_no=_gen_order_no(db, "in"), move_type="in",
        supplier_id=po.supplier_id, purchase_order_id=po.id, use_dept="",
        total_quantity=0, total_amount=0, operator_id=user.id, remark=body.remark,
    )
    db.add(order)
    db.flush()
    total_qty, total_amount = 0.0, 0.0
    in_rows = []
    for it in body.items:
        reagent = db.get(Reagent, it.reagent_id)
        if not reagent:
            db.rollback()
            raise HTTPException(status_code=404, detail=f"试剂不存在 id={it.reagent_id}")
        if not it.batch_no or not it.batch_no.strip():
            db.rollback()
            raise HTTPException(status_code=400, detail=f"试剂「{reagent.name}」的批号不能为空")
        # 厂家固定为试剂的生产厂家，无需选择
        item_supplier = reagent.manufacturer_id
        # 关联采购订单时：校验厂家一致、入库量不超过订单剩余量
        if po:
            if po.supplier_id != item_supplier:
                db.rollback()
                raise HTTPException(
                    status_code=400,
                    detail=f"试剂「{reagent.name}」的生产厂家与采购订单 {po.order_no} 的厂家不一致",
                )
            po_item = next((x for x in po.items if x.reagent_id == it.reagent_id), None)
            if not po_item:
                db.rollback()
                raise HTTPException(status_code=400, detail=f"试剂「{reagent.name}」不在采购订单 {po.order_no} 中")
            if po_item.received_quantity + it.quantity > po_item.quantity + 0.001:
                db.rollback()
                raise HTTPException(
                    status_code=400,
                    detail=f"试剂「{reagent.name}」本次入库 {it.quantity} 超过采购订单剩余数量 "
                           f"{po_item.quantity - po_item.received_quantity}",
                )
        # 未填有效期时，按生产日期 + 试剂保质期自动计算有效期至
        expiry = it.expiry_date or _calc_expiry(it.production_date, reagent.shelf_life, reagent.shelf_life_unit)
        if not expiry:
            db.rollback()
            raise HTTPException(
                status_code=400,
                detail=f"试剂「{reagent.name}」批次「{it.batch_no}」的有效期至不能为空，请填写有效期或生产日期（按保质期自动计算）",
            )
        if expiry < date.today().isoformat():
            db.rollback()
            raise HTTPException(
                status_code=400,
                detail=f"试剂「{reagent.name}」批次「{it.batch_no}」的有效期 {expiry} 早于今日，已过期不能入库",
            )
        stock = db.query(Stock).filter(
            Stock.reagent_id == it.reagent_id, Stock.batch_no == it.batch_no
        ).first()
        if not stock:
            stock = Stock(reagent_id=it.reagent_id, batch_no=it.batch_no, quantity=0)
            db.add(stock)
        stock.quantity += it.quantity
        if it.production_date:
            stock.production_date = it.production_date
        if expiry:
            stock.expiry_date = expiry
        amount = round(it.quantity * it.unit_price, 2)
        total_qty += it.quantity
        total_amount += amount
        in_rows.append((it.reagent_id, it.quantity))
        db.add(InventoryOrderItem(
            order_id=order.id, reagent_id=it.reagent_id, supplier_id=item_supplier,
            batch_no=it.batch_no,
            production_date=it.production_date, expiry_date=expiry,
            quantity=it.quantity, unit_price=it.unit_price, amount=amount, remark=it.remark,
        ))
        # 同步写库存流水，供仪表盘/趋势统计使用
        db.add(InventoryMovement(
            reagent_id=it.reagent_id, move_type="in", quantity=it.quantity,
            unit_price=it.unit_price, supplier_id=item_supplier, use_dept="",
            batch_no=it.batch_no, production_date=it.production_date, expiry_date=expiry,
            operator_id=user.id, remark=f"[{order.order_no}] {it.remark}",
        ))
    order.total_quantity = round(total_qty, 2)
    order.total_amount = round(total_amount, 2)
    db.commit()
    if po:
        apply_inbound(db, po.id, in_rows)
    db.refresh(order)
    return _order_out(order)


@router.post("/orders/out", summary="出库单（一单多试剂、多个批号，按批次扣减库存）")
def stock_out_order(body: StockOutOrderCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    order = InventoryOrder(
        order_no=_gen_order_no(db, "out"), move_type="out",
        supplier_id=None, use_dept=body.use_dept, receiver=body.receiver,
        total_quantity=0, total_amount=0, operator_id=user.id, remark=body.remark,
    )
    db.add(order)
    db.flush()
    total_qty, total_amount = 0.0, 0.0
    for it in body.items:
        reagent = db.get(Reagent, it.reagent_id)
        if not reagent:
            db.rollback()
            raise HTTPException(status_code=404, detail=f"试剂不存在 id={it.reagent_id}")
        if not it.batch_no or not it.batch_no.strip():
            db.rollback()
            raise HTTPException(status_code=400, detail=f"试剂「{reagent.name}」必须选择出库批次")
        stock = db.query(Stock).filter(
            Stock.reagent_id == it.reagent_id, Stock.batch_no == it.batch_no
        ).first()
        current = stock.quantity if stock else 0
        if current < it.quantity:
            db.rollback()
            raise HTTPException(
                status_code=400,
                detail=f"批次「{it.batch_no or '未填写批号'}」库存不足，当前库存 {current} {reagent.unit}",
            )
        stock.quantity = current - it.quantity
        # 出库明细带出批号的生产日期/有效期/参考单价，保证明细详尽
        last_in = db.query(InventoryMovement).filter(
            InventoryMovement.reagent_id == it.reagent_id,
            InventoryMovement.batch_no == it.batch_no,
            InventoryMovement.move_type == "in",
        ).order_by(InventoryMovement.move_time.desc()).first()
        unit_price = last_in.unit_price if last_in else 0
        amount = round(it.quantity * unit_price, 2)
        total_qty += it.quantity
        total_amount += amount
        db.add(InventoryOrderItem(
            order_id=order.id, reagent_id=it.reagent_id, batch_no=it.batch_no,
            production_date=stock.production_date, expiry_date=stock.expiry_date,
            quantity=it.quantity, unit_price=unit_price, amount=amount, remark=it.remark,
        ))
        db.add(InventoryMovement(
            reagent_id=it.reagent_id, move_type="out", quantity=it.quantity,
            unit_price=unit_price, supplier_id=None, use_dept=body.use_dept,
            batch_no=it.batch_no, production_date=stock.production_date, expiry_date=stock.expiry_date,
            operator_id=user.id, remark=f"[{order.order_no}] {it.remark}",
        ))
    order.total_quantity = round(total_qty, 2)
    order.total_amount = round(total_amount, 2)
    db.commit()
    db.refresh(order)
    return _order_out(order)


@router.post("/orders/return", summary="回退单（回退过期试剂，退厂家或销毁）")
def stock_return_order(body: StockReturnOrderCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if body.return_dest not in ("返厂", "销毁"):
        raise HTTPException(status_code=400, detail="回退去向只能是「返厂」或「销毁」")
    order = InventoryOrder(
        order_no=_gen_order_no(db, "return"), move_type="return",
        supplier_id=None, use_dept=body.return_dest, receiver=body.receiver,
        return_date=body.return_date, return_dest=body.return_dest,
        total_quantity=0, total_amount=0, operator_id=user.id, remark=body.remark,
    )
    db.add(order)
    db.flush()
    total_qty, total_amount = 0.0, 0.0
    for it in body.items:
        reagent = db.get(Reagent, it.reagent_id)
        if not reagent:
            db.rollback()
            raise HTTPException(status_code=404, detail=f"试剂不存在 id={it.reagent_id}")
        if not it.batch_no or not it.batch_no.strip():
            db.rollback()
            raise HTTPException(status_code=400, detail=f"试剂「{reagent.name}」必须选择回退批次")
        stock = db.query(Stock).filter(
            Stock.reagent_id == it.reagent_id, Stock.batch_no == it.batch_no
        ).first()
        current = stock.quantity if stock else 0
        if current < it.quantity:
            db.rollback()
            raise HTTPException(
                status_code=400,
                detail=f"批次「{it.batch_no or '未填写批号'}」库存不足，当前库存 {current} {reagent.unit}",
            )
        stock.quantity = current - it.quantity
        # 参考最近一次入库单价，保持明细金额完整
        last_in = db.query(InventoryMovement).filter(
            InventoryMovement.reagent_id == it.reagent_id,
            InventoryMovement.batch_no == it.batch_no,
            InventoryMovement.move_type == "in",
        ).order_by(InventoryMovement.move_time.desc()).first()
        unit_price = last_in.unit_price if last_in else 0
        amount = round(it.quantity * unit_price, 2)
        total_qty += it.quantity
        total_amount += amount
        db.add(InventoryOrderItem(
            order_id=order.id, reagent_id=it.reagent_id, batch_no=it.batch_no,
            production_date=stock.production_date, expiry_date=stock.expiry_date,
            quantity=it.quantity, unit_price=unit_price, amount=amount, remark=it.remark,
        ))
        db.add(InventoryMovement(
            reagent_id=it.reagent_id, move_type="return", quantity=it.quantity,
            unit_price=unit_price, supplier_id=None, use_dept=body.return_dest,
            batch_no=it.batch_no, production_date=stock.production_date, expiry_date=stock.expiry_date,
            operator_id=user.id, remark=f"[{order.order_no}] {body.return_dest} {it.remark}",
        ))
    order.total_quantity = round(total_qty, 2)
    order.total_amount = round(total_amount, 2)
    db.commit()
    db.refresh(order)
    return _order_out(order)


def _order_query(db: Session, move_type: str = "", reagent_id: int | None = None,
                 keyword: str = "", start: str = "", end: str = ""):
    """出入库单据公共查询（含明细），按条件过滤"""
    q = db.query(InventoryOrder).options(
        joinedload(InventoryOrder.supplier), joinedload(InventoryOrder.operator),
        joinedload(InventoryOrder.purchase_order),
        joinedload(InventoryOrder.items).joinedload(InventoryOrderItem.reagent),
        joinedload(InventoryOrder.items).joinedload(InventoryOrderItem.supplier),
    )
    if move_type in ("in", "out", "return"):
        q = q.filter(InventoryOrder.move_type == move_type)
    if reagent_id:
        q = q.filter(InventoryOrder.items.any(InventoryOrderItem.reagent_id == reagent_id))
    if keyword:
        like = f"%{keyword}%"
        q = q.filter(or_(InventoryOrder.order_no.like(like), InventoryOrder.remark.like(like),
                         InventoryOrder.use_dept.like(like)))
    if start:
        q = q.filter(InventoryOrder.created_at >= datetime.fromisoformat(start))
    if end:
        q = q.filter(InventoryOrder.created_at <= datetime.fromisoformat(end))
    return q.order_by(InventoryOrder.created_at.desc(), InventoryOrder.id.desc())


@router.get("/orders", summary="出入库单据列表（含明细）")
def list_orders(move_type: str = "", reagent_id: int | None = None, keyword: str = "", start: str = "", end: str = "",
                db: Session = Depends(get_db)):
    q = _order_query(db, move_type, reagent_id, keyword, start, end)
    return [_order_out(o) for o in q.limit(1000).all()]


@router.get("/orders/export", summary="导出出入库明细(Excel)")
def export_orders(move_type: str = "", reagent_id: int | None = None, keyword: str = "", start: str = "", end: str = "",
                  order_ids: str = "", db: Session = Depends(get_db)):
    q = _order_query(db, move_type, reagent_id, keyword, start, end)
    if order_ids:
        ids = [int(x) for x in order_ids.split(",") if x.strip().isdigit()]
        if ids:
            q = q.filter(InventoryOrder.id.in_(ids))
    orders = q.limit(10000).all()

    headers = ["日期", "单号", "名称", "类型", "厂家", "批号", "数量", "单位", "单价", "金额", "入库人", "领用人签字"]
    thin = Side(style="thin", color="BFBFBF")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    wb = Workbook()
    ws = wb.active
    ws.title = "出入库明细"

    # 标题
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
    title = ws.cell(row=1, column=1, value="试剂出入库明细表")
    title.font = Font(size=16, bold=True)
    title.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 30

    # 导出时间与筛选条件
    conds = []
    if move_type == "in":
        conds.append("类型：入库单")
    elif move_type == "out":
        conds.append("类型：出库单")
    elif move_type == "return":
        conds.append("类型：回退单")
    if reagent_id:
        reagent = db.get(Reagent, reagent_id)
        if reagent:
            conds.append(f"试剂：{reagent.name}")
    if keyword:
        conds.append(f"关键词：{keyword}")
    if start:
        conds.append(f"时间：{start[:10]} 至 {end[:10]}")
    if not conds:
        conds.append("全部")
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(headers))
    sub = ws.cell(row=2, column=1, value=f"导出时间：{datetime.now():%Y-%m-%d %H:%M}    筛选条件：{'，'.join(conds)}")
    sub.font = Font(size=9, color="808080")

    # 表头
    header_row = 4
    for j, h in enumerate(headers, 1):
        cell = ws.cell(row=header_row, column=j, value=h)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="4472C4")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border
    ws.row_dimensions[header_row].height = 20

    # 明细
    total_qty = 0.0
    total_amount = 0.0
    r = header_row + 1
    for o in orders:
        for it in o.items:
            type_label = {"in": "入库", "out": "出库", "return": "回退"}.get(o.move_type, o.move_type)
            operator = (o.operator.real_name or o.operator.username) if (o.move_type == "in" and o.operator) else ""
            date_str = o.return_date or o.created_at.strftime("%Y-%m-%d")
            values = [
                date_str,
                o.order_no,
                f"{it.reagent.name}（{it.reagent.spec or '-'}）" if it.reagent else "",
                type_label,
                it.supplier.name if it.supplier else "",
                it.batch_no or "",
                it.quantity,
                it.reagent.unit if it.reagent else "",
                it.unit_price,
                it.amount,
                operator,
                o.receiver if o.move_type in ("out", "return") else "",  # 领用人/经手人
            ]
            for j, v in enumerate(values, 1):
                cell = ws.cell(row=r, column=j, value=v)
                cell.border = border
                if j in (1, 4, 5, 6):
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                elif j in (7, 9, 10):
                    cell.number_format = "0.00"
                    cell.alignment = Alignment(horizontal="right", vertical="center")
            type_cell = ws.cell(row=r, column=4)
            type_cell.font = Font(color="1F8A2C" if type_label == "入库" else ("D93025" if type_label == "出库" else "7B1FA2"))
            total_qty += it.quantity
            total_amount += it.amount
            r += 1

    # 合计
    if r > header_row + 1:
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=5)
        ws.cell(row=r, column=1, value="合计").font = Font(bold=True)
        for j in range(1, len(headers) + 1):
            ws.cell(row=r, column=j).border = border
        qty_cell = ws.cell(row=r, column=7, value=round(total_qty, 2))
        amt_cell = ws.cell(row=r, column=10, value=round(total_amount, 2))
        for c in (qty_cell, amt_cell):
            c.font = Font(bold=True)
            c.number_format = "0.00"

    # 列宽
    widths = [12, 17, 30, 8, 16, 14, 12, 8, 11, 13, 12, 16]
    for j, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.freeze_panes = "A5"

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    filename = f"试剂出入库明细表_{datetime.now():%Y%m%d_%H%M%S}.xlsx"
    return Response(
        content=buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"},
    )


@router.get("/orders/{oid}", summary="出入库单据详情")
def get_order(oid: int, db: Session = Depends(get_db)):
    o = db.query(InventoryOrder).options(
        joinedload(InventoryOrder.supplier), joinedload(InventoryOrder.operator),
        joinedload(InventoryOrder.items).joinedload(InventoryOrderItem.reagent),
        joinedload(InventoryOrder.items).joinedload(InventoryOrderItem.supplier),
    ).filter(InventoryOrder.id == oid).first()
    if not o:
        raise HTTPException(status_code=404, detail="单据不存在")
    return _order_out(o)
