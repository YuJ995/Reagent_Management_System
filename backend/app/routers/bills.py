from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import enforce_module_permission, get_current_user
from ..models import Bill, BillOrder, InventoryOrder, InventoryOrderItem, PurchaseOrder, Supplier, User
from ..schemas import BillCreate, BillOut, BillSettle

router = APIRouter(prefix="/bills", tags=["账单管理"], dependencies=[Depends(enforce_module_permission)])

STATUS_TEXT = {"unsettled": "未结", "partial": "部分结算", "settled": "已结"}


def _gen_bill_no(db: Session) -> str:
    """账单号：BILL + yyyymmdd + 3位流水"""
    prefix = f"BILL{datetime.now():%Y%m%d}"
    last = db.query(Bill).filter(Bill.bill_no.like(f"{prefix}%")).order_by(Bill.bill_no.desc()).first()
    seq = 1
    if last:
        try:
            seq = int(last.bill_no[-3:]) + 1
        except ValueError:
            seq = 1
    return f"{prefix}{seq:03d}"


def _item_supplier_id(item: InventoryOrderItem) -> int | None:
    """入库批次行的厂家归属：明细行厂家优先，其次单据厂家"""
    if item.supplier_id:
        return item.supplier_id
    if item.order and item.order.supplier_id:
        return item.order.supplier_id
    return None


def _item_brief(item: InventoryOrderItem) -> dict:
    return {
        "id": item.id,
        "order_no": item.order.order_no if item.order else "",
        "in_time": item.order.created_at if item.order else None,
        "reagent_id": item.reagent_id,
        "reagent_name": item.reagent.name if item.reagent else "",
        "spec": item.reagent.spec if item.reagent else "",
        "unit": item.reagent.unit if item.reagent else "",
        "batch_no": item.batch_no,
        "quantity": item.quantity,
        "unit_price": item.unit_price,
        "amount": item.amount,
    }


def _bill_out(bill: Bill) -> dict:
    items = [_item_brief(i) for i in bill.items]
    items.sort(key=lambda x: str(x["in_time"]))
    return {
        "id": bill.id,
        "bill_no": bill.bill_no,
        "supplier_id": bill.supplier_id,
        "supplier_name": bill.supplier.name if bill.supplier else "",
        "purchase_order_id": bill.purchase_order_id,
        "purchase_order_no": bill.purchase_order.order_no if bill.purchase_order else "",
        "item_count": len(items),
        "total_quantity": round(sum(i["quantity"] for i in items), 2),
        "total_amount": bill.total_amount,
        "settled_amount": bill.settled_amount,
        "unpaid_amount": round(bill.total_amount - bill.settled_amount, 2),
        "status": bill.status,
        "settle_time": bill.settle_time,
        "remark": bill.remark,
        "created_at": bill.created_at,
        "items": items,
    }


@router.get("", response_model=list[BillOut], summary="账单列表")
def list_bills(supplier_id: int = 0, status: str = "", keyword: str = "",
               db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(Bill)
    if supplier_id:
        q = q.filter(Bill.supplier_id == supplier_id)
    if status:
        q = q.filter(Bill.status == status)
    if keyword:
        like = f"%{keyword}%"
        q = q.filter(or_(Bill.bill_no.like(like), Bill.supplier.has(Supplier.name.like(like))))
    return [_bill_out(b) for b in q.order_by(Bill.created_at.desc(), Bill.id.desc()).all()]


@router.get("/available-orders", summary="某厂家可生成账单的采购订单")
def list_available_orders(supplier_id: int,
                          db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """返回该厂家下尚未生成账单、且已有入库记录的采购订单"""
    orders = db.query(PurchaseOrder).filter(PurchaseOrder.supplier_id == supplier_id).all()
    result = []
    for po in orders:
        if db.query(Bill).filter(Bill.purchase_order_id == po.id).first():
            continue  # 一张订单一张账单，已生成过的不再列出
        in_ids = [o.id for o in po.in_orders]
        if not in_ids:
            continue
        rows = db.query(InventoryOrderItem).filter(InventoryOrderItem.order_id.in_(in_ids)).all()
        result.append({
            "id": po.id,
            "order_no": po.order_no,
            "order_date": po.order_date,
            "status": po.status,
            "supplier_id": po.supplier_id,
            "total_amount": round(sum(it.amount for it in rows), 2),
            "item_count": len(rows),
            "total_quantity": round(sum(it.quantity for it in rows), 2),
        })
    result.sort(key=lambda x: x["order_no"])
    return result


@router.post("", response_model=BillOut, summary="生成账单（按采购订单，一张订单一张账单）")
def create_bill(body: BillCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    supplier = db.get(Supplier, body.supplier_id)
    if not supplier:
        raise HTTPException(status_code=404, detail="厂家不存在")
    po = db.get(PurchaseOrder, body.purchase_order_id)
    if not po:
        raise HTTPException(status_code=404, detail="采购订单不存在")
    if po.supplier_id != body.supplier_id:
        raise HTTPException(status_code=400, detail="采购订单与所选厂家不匹配")
    existing = db.query(Bill).filter(Bill.purchase_order_id == po.id).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"采购订单 {po.order_no} 已生成账单 {existing.bill_no}，一张订单只能生成一张账单")

    in_ids = [o.id for o in po.in_orders]
    if not in_ids:
        raise HTTPException(status_code=400, detail=f"采购订单 {po.order_no} 还没有入库记录，不能生成账单")
    items = db.query(InventoryOrderItem).filter(InventoryOrderItem.order_id.in_(in_ids)).all()
    matched = []
    for it in items:
        if db.query(BillOrder).filter(BillOrder.item_id == it.id).first():
            continue
        matched.append(it)
    if not matched:
        raise HTTPException(status_code=400, detail=f"采购订单 {po.order_no} 的入库明细均已结算，不能生成账单")

    bill = Bill(
        bill_no=_gen_bill_no(db),
        supplier_id=body.supplier_id,
        purchase_order_id=po.id,
        total_amount=round(sum(it.amount for it in matched), 2),
        status="unsettled",
        remark=body.remark,
    )
    db.add(bill)
    db.flush()
    for it in matched:
        db.add(BillOrder(bill_id=bill.id, item_id=it.id))
    db.commit()
    db.refresh(bill)
    return _bill_out(bill)


@router.post("/{bill_id}/settle", response_model=BillOut, summary="结算登记")
def settle_bill(bill_id: int, body: BillSettle, db: Session = Depends(get_db),
                user: User = Depends(get_current_user)):
    bill = db.get(Bill, bill_id)
    if not bill:
        raise HTTPException(status_code=404, detail="账单不存在")
    if bill.status == "settled":
        raise HTTPException(status_code=400, detail="账单已结清，无需再次结算")
    if body.amount > round(bill.total_amount - bill.settled_amount, 2) + 0.001:
        raise HTTPException(status_code=400, detail="结算金额不能超过未结金额")
    bill.settled_amount = round(bill.settled_amount + body.amount, 2)
    if bill.settled_amount >= bill.total_amount:
        bill.settled_amount = bill.total_amount
        bill.status = "settled"
        bill.settle_time = datetime.now()
    else:
        bill.status = "partial"
    if body.remark:
        bill.remark = (bill.remark + "；" + body.remark) if bill.remark else body.remark
    db.commit()
    db.refresh(bill)
    return _bill_out(bill)


@router.delete("/{bill_id}", summary="删除账单")
def delete_bill(bill_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    bill = db.get(Bill, bill_id)
    if not bill:
        raise HTTPException(status_code=404, detail="账单不存在")
    db.delete(bill)
    db.commit()
    return {"ok": True}
