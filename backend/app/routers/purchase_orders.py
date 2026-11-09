"""采购订单管理：手动创建订单，入库时关联，账单按订单结算"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..deps import enforce_module_permission, get_current_user
from ..models import Bill, InventoryOrder, PurchaseOrder, PurchaseOrderItem, Reagent, Supplier, User
from ..schemas import PurchaseOrderCreate, PurchaseOrderOut

router = APIRouter(prefix="/purchase-orders", tags=["采购订单"], dependencies=[Depends(enforce_module_permission)])

STATUS_TEXT = {"open": "待入库", "partial": "部分入库", "done": "已入库完成"}


def _gen_po_no(db: Session) -> str:
    prefix = f"PO{datetime.now():%Y%m%d}"
    last = db.query(PurchaseOrder).filter(
        PurchaseOrder.order_no.like(f"{prefix}%")
    ).order_by(PurchaseOrder.order_no.desc()).first()
    seq = 1
    if last:
        try:
            seq = int(last.order_no[-3:]) + 1
        except ValueError:
            seq = 1
    return f"{prefix}{seq:03d}"


def _po_out(po: PurchaseOrder) -> PurchaseOrderOut:
    return PurchaseOrderOut(
        id=po.id,
        order_no=po.order_no,
        supplier_id=po.supplier_id,
        supplier_name=po.supplier.name if po.supplier else "",
        order_date=po.order_date,
        status=po.status,
        total_amount=po.total_amount,
        remark=po.remark,
        created_at=po.created_at,
        items=[
            {
                "id": it.id,
                "reagent_id": it.reagent_id,
                "reagent_name": it.reagent.name if it.reagent else "",
                "spec": it.reagent.spec if it.reagent else "",
                "unit": it.reagent.unit if it.reagent else "",
                "quantity": it.quantity,
                "unit_price": it.unit_price,
                "amount": it.amount,
                "received_quantity": it.received_quantity,
                "remark": it.remark,
            }
            for it in sorted(po.items, key=lambda x: x.id)
        ],
    )


def _po_query(db: Session, supplier_id: int = 0, status: str = "", keyword: str = ""):
    q = db.query(PurchaseOrder).options(
        joinedload(PurchaseOrder.supplier),
        joinedload(PurchaseOrder.items).joinedload(PurchaseOrderItem.reagent),
    )
    if supplier_id:
        q = q.filter(PurchaseOrder.supplier_id == supplier_id)
    if status in STATUS_TEXT:
        q = q.filter(PurchaseOrder.status == status)
    if keyword:
        like = f"%{keyword}%"
        q = q.filter(or_(PurchaseOrder.order_no.like(like),
                         PurchaseOrder.supplier.has(Supplier.name.like(like))))
    return q.order_by(PurchaseOrder.created_at.desc(), PurchaseOrder.id.desc())


@router.get("", response_model=list[PurchaseOrderOut], summary="采购订单列表")
def list_purchase_orders(supplier_id: int = 0, status: str = "", keyword: str = "",
                         db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [_po_out(o) for o in _po_query(db, supplier_id, status, keyword).limit(1000).all()]


@router.get("/{oid}", response_model=PurchaseOrderOut, summary="采购订单详情")
def get_purchase_order(oid: int, db: Session = Depends(get_db),
                       user: User = Depends(get_current_user)):
    po = db.query(PurchaseOrder).options(
        joinedload(PurchaseOrder.supplier),
        joinedload(PurchaseOrder.items).joinedload(PurchaseOrderItem.reagent),
    ).filter(PurchaseOrder.id == oid).first()
    if not po:
        raise HTTPException(status_code=404, detail="采购订单不存在")
    return _po_out(po)


@router.post("", response_model=PurchaseOrderOut, summary="创建采购订单")
def create_purchase_order(body: PurchaseOrderCreate, db: Session = Depends(get_db),
                          user: User = Depends(get_current_user)):
    supplier = db.get(Supplier, body.supplier_id)
    if not supplier:
        raise HTTPException(status_code=404, detail="厂家不存在")

    po = PurchaseOrder(
        order_no=_gen_po_no(db),
        supplier_id=body.supplier_id,
        order_date=body.order_date or datetime.now().strftime("%Y-%m-%d"),
        status="open",
        total_amount=0,
        remark=body.remark,
    )
    db.add(po)
    db.flush()
    total = 0.0
    for it in body.items:
        reagent = db.get(Reagent, it.reagent_id)
        if not reagent:
            db.rollback()
            raise HTTPException(status_code=404, detail=f"试剂不存在 id={it.reagent_id}")
        amount = round(it.quantity * it.unit_price, 2)
        total += amount
        db.add(PurchaseOrderItem(
            order_id=po.id, reagent_id=it.reagent_id,
            quantity=it.quantity, unit_price=it.unit_price,
            amount=amount, received_quantity=0, remark=it.remark,
        ))
    po.total_amount = round(total, 2)
    db.commit()
    db.refresh(po)
    return _po_out(po)


@router.delete("/{oid}", summary="删除采购订单")
def delete_purchase_order(oid: int, db: Session = Depends(get_db),
                          user: User = Depends(get_current_user)):
    po = db.get(PurchaseOrder, oid)
    if not po:
        raise HTTPException(status_code=404, detail="采购订单不存在")
    if db.query(InventoryOrder).filter(InventoryOrder.purchase_order_id == oid).first():
        raise HTTPException(status_code=400, detail="该订单已有关联的入库单，不能删除")
    if db.query(Bill).filter(Bill.purchase_order_id == oid).first():
        raise HTTPException(status_code=400, detail="该订单已生成账单，不能删除")
    db.delete(po)
    db.commit()
    return {"ok": True}


def apply_inbound(db: Session, po_id: int, in_rows: list[tuple[int, float]]) -> None:
    """入库成功后回写订单已入库数量并更新状态。
    in_rows: [(reagent_id, quantity), ...]"""
    po = db.get(PurchaseOrder, po_id)
    if not po:
        return
    for r in po.items:
        qty = sum(q for rid, q in in_rows if rid == r.reagent_id)
        r.received_quantity = round(min(r.quantity, r.received_quantity + qty), 2)
    po.status = "done" if all(it.received_quantity >= it.quantity - 0.001 for it in po.items) else "partial"
    db.commit()
