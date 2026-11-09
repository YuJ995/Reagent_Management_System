import os
import re
import uuid
from collections import defaultdict
from datetime import date, datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from ..config import settings
from ..database import get_db
from ..deps import enforce_module_permission, get_current_user
from ..models import InventoryMovement, Reagent, ReagentDocument, Stock, StorageArea, Supplier, User
from ..schemas import ReagentCreate, ReagentDocumentOut, ReagentOut, ReagentUpdate

router = APIRouter(prefix="/reagents", tags=["试剂管理"], dependencies=[Depends(enforce_module_permission)])


def _save_reagent_doc(file: UploadFile) -> str:
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in settings.ALLOWED_EXT:
        raise HTTPException(status_code=400, detail=f"不支持的文件类型 {ext}，仅支持 PDF/JPG/PNG")
    rel_dir = os.path.join(settings.UPLOAD_DIR, "reagents")
    os.makedirs(rel_dir, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{ext}"
    path = os.path.join(rel_dir, filename)
    with open(path, "wb") as f:
        f.write(file.file.read())
    return os.path.join("reagents", filename)


def _remove_reagent_doc(rel_path: str):
    try:
        os.remove(os.path.join(settings.UPLOAD_DIR, rel_path))
    except OSError:
        pass


def _doc_to_out(doc: ReagentDocument) -> ReagentDocumentOut:
    return ReagentDocumentOut(
        id=doc.id,
        reagent_id=doc.reagent_id,
        reagent_name=doc.reagent.name if doc.reagent else "",
        reagent_code=doc.reagent.code if doc.reagent else None,
        doc_type=doc.doc_type,
        doc_name=doc.doc_name,
        file_name=doc.file_name,
        file_size=doc.file_size,
        uploaded_at=doc.uploaded_at,
    )


def _to_out(r: Reagent, stock_qty: float) -> ReagentOut:
    out = ReagentOut.model_validate(r)
    out.manufacturer_name = r.manufacturer.name if r.manufacturer else ""
    out.area_name = r.area.name if r.area else ""
    out.stock_quantity = stock_qty
    return out


@router.get("", response_model=list[ReagentOut], summary="试剂列表")
def list_reagents(keyword: str = "", manufacturer_id: int | None = None,
                  area_id: int | None = None, is_medical: bool | None = None,
                  db: Session = Depends(get_db)):
    q = db.query(Reagent).options(joinedload(Reagent.manufacturer), joinedload(Reagent.area))
    if keyword:
        like = f"%{keyword}%"
        q = q.filter(or_(Reagent.name.like(like), Reagent.spec.like(like), Reagent.cas_no.like(like)))
    if manufacturer_id is not None:
        q = q.filter(Reagent.manufacturer_id == manufacturer_id)
    if area_id is not None:
        q = q.filter(Reagent.area_id == area_id)
    if is_medical is not None:
        q = q.filter(Reagent.is_medical == is_medical)
    reagents = q.order_by(Reagent.id.desc()).all()
    stock_rows = db.query(Stock).all()
    stock_map: dict[int, float] = {}
    stock_by_reagent: dict[int, list[Stock]] = defaultdict(list)
    for s in stock_rows:
        stock_map[s.reagent_id] = stock_map.get(s.reagent_id, 0) + s.quantity
        stock_by_reagent[s.reagent_id].append(s)
    today = date.today()
    result = []
    for r in reagents:
        out = _to_out(r, stock_map.get(r.id, 0))
        batches = []
        if r.expiry_alert_days > 0:
            for s in stock_by_reagent.get(r.id, []):
                if not s.expiry_date or s.quantity <= 0:
                    continue
                try:
                    remaining = (datetime.strptime(s.expiry_date, "%Y-%m-%d").date() - today).days
                except ValueError:
                    continue
                # 剩余天数小于预警天数即预警（含已过期批次）
                if remaining < r.expiry_alert_days:
                    batches.append({
                        "batch_no": s.batch_no,
                        "expiry_date": s.expiry_date,
                        "remaining_days": remaining,
                        "quantity": s.quantity,
                    })
        batches.sort(key=lambda b: b["remaining_days"])
        out.expiry_alert_count = len(batches)
        out.expiry_alert_batches = batches
        result.append(out)
    return result


@router.get("/options", summary="试剂下拉选项")
def reagent_options(keyword: str = "", db: Session = Depends(get_db)):
    q = db.query(Reagent).options(joinedload(Reagent.manufacturer))
    if keyword:
        q = q.filter(Reagent.name.like(f"%{keyword}%"))
    stock_map: dict[int, float] = {}
    for s in db.query(Stock).all():
        stock_map[s.reagent_id] = stock_map.get(s.reagent_id, 0) + s.quantity
    return [
        {
            "id": r.id,
            "code": r.code,
            "barcode": r.barcode,
            "name": r.name,
            "spec": r.spec,
            "unit": r.unit,
            "manufacturer_id": r.manufacturer_id,
            "manufacturer_name": r.manufacturer.name if r.manufacturer else "",
            "storage_env": r.storage_env,
            "shelf_life": r.shelf_life,
            "shelf_life_unit": r.shelf_life_unit,
            "stock": stock_map.get(r.id, 0),
            "min_stock": r.min_stock,
        }
        for r in q.order_by(Reagent.name).limit(500).all()
    ]


@router.post("", response_model=ReagentOut, summary="新增试剂")
def create_reagent(body: ReagentCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    if not db.get(Supplier, body.manufacturer_id):
        raise HTTPException(status_code=400, detail="所选生产厂家不存在")
    if not db.get(StorageArea, body.area_id):
        raise HTTPException(status_code=400, detail="所选库区不存在")
    if db.query(Reagent).filter(Reagent.code == body.code).first():
        raise HTTPException(status_code=400, detail=f"试剂编码「{body.code}」已存在，请更换")
    if body.barcode and db.query(Reagent).filter(Reagent.barcode == body.barcode).first():
        raise HTTPException(status_code=400, detail=f"试剂条码「{body.barcode}」已被其他试剂使用，请更换")
    r = Reagent(**body.model_dump())
    db.add(r)
    db.flush()
    # 初始库存为 0
    db.add(Stock(reagent_id=r.id, quantity=0))
    db.commit()
    db.refresh(r)
    return _to_out(r, 0)


@router.get("/next-code", summary="生成下一个试剂编码")
def next_reagent_code(db: Session = Depends(get_db)):
    max_num = 0
    for (code,) in db.query(Reagent.code).all():
        if code:
            m = re.fullmatch(r"PZ-(\d+)", code)
            if m:
                max_num = max(max_num, int(m.group(1)))
    return {"code": f"PZ-{max_num + 1:06d}"}


@router.get("/by-barcode/{barcode}", summary="按条码查找试剂")
def reagent_by_barcode(barcode: str, db: Session = Depends(get_db)):
    r = db.query(Reagent).options(joinedload(Reagent.manufacturer))\
        .filter(Reagent.barcode == barcode).first()
    if not r:
        raise HTTPException(status_code=404, detail="未找到该条码对应的试剂")
    stock_qty = db.query(func.coalesce(func.sum(Stock.quantity), 0))\
        .filter(Stock.reagent_id == r.id).scalar() or 0
    return {
        "id": r.id,
        "code": r.code,
        "barcode": r.barcode,
        "name": r.name,
        "spec": r.spec,
        "unit": r.unit,
        "manufacturer_id": r.manufacturer_id,
        "manufacturer_name": r.manufacturer.name if r.manufacturer else "",
        "storage_env": r.storage_env,
        "shelf_life": r.shelf_life,
        "shelf_life_unit": r.shelf_life_unit,
        "stock": stock_qty,
        "min_stock": r.min_stock,
    }


@router.get("/documents", response_model=list[ReagentDocumentOut], summary="全部品种材料列表")
def list_all_reagent_documents(keyword: str = "", db: Session = Depends(get_db)):
    q = db.query(ReagentDocument).options(joinedload(ReagentDocument.reagent))
    if keyword:
        q = q.join(Reagent).filter(Reagent.name.like(f"%{keyword}%"))
    return [_doc_to_out(d) for d in q.order_by(ReagentDocument.id.desc()).limit(2000).all()]


@router.delete("/documents/{doc_id}", summary="删除品种材料")
def delete_reagent_document(doc_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    doc = db.get(ReagentDocument, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文件不存在")
    _remove_reagent_doc(doc.file_path)
    db.delete(doc)
    db.commit()
    return {"ok": True}


@router.get("/documents/{doc_id}/file", summary="预览品种材料")
def preview_reagent_document(doc_id: int, db: Session = Depends(get_db)):
    doc = db.get(ReagentDocument, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文件不存在")
    path = os.path.join(settings.UPLOAD_DIR, doc.file_path)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="文件已丢失")
    return FileResponse(path, filename=doc.file_name)


@router.get("/{reagent_id}/documents", response_model=list[ReagentDocumentOut], summary="某试剂品种材料列表")
def list_reagent_documents(reagent_id: int, db: Session = Depends(get_db)):
    if not db.get(Reagent, reagent_id):
        raise HTTPException(status_code=404, detail="试剂不存在")
    docs = db.query(ReagentDocument).options(joinedload(ReagentDocument.reagent))\
        .filter(ReagentDocument.reagent_id == reagent_id)\
        .order_by(ReagentDocument.id.desc()).all()
    return [_doc_to_out(d) for d in docs]


@router.post("/{reagent_id}/documents", response_model=ReagentDocumentOut, summary="上传品种材料")
def upload_reagent_document(reagent_id: int, file: UploadFile = File(...),
                            doc_type: str = Form("其他"), doc_name: str = Form(""),
                            replace: bool = Form(False),
                            db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    if not db.get(Reagent, reagent_id):
        raise HTTPException(status_code=404, detail="试剂不存在")
    if doc_type not in ReagentDocument.DOC_TYPES:
        raise HTTPException(status_code=400, detail=f"文件类型必须是：{'、'.join(ReagentDocument.DOC_TYPES)}")
    if not doc_name:
        doc_name = file.filename or "材料文件"
    if replace:
        for old in db.query(ReagentDocument).filter(
            ReagentDocument.reagent_id == reagent_id,
            ReagentDocument.doc_type == doc_type,
        ).all():
            _remove_reagent_doc(old.file_path)
            db.delete(old)
        db.flush()
    rel_path = _save_reagent_doc(file)
    doc = ReagentDocument(
        reagent_id=reagent_id,
        doc_type=doc_type,
        doc_name=doc_name,
        file_name=file.filename or doc_name,
        file_path=rel_path,
        file_size=os.path.getsize(os.path.join(settings.UPLOAD_DIR, rel_path)),
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return _doc_to_out(doc)


@router.get("/{reagent_id}", response_model=ReagentOut, summary="试剂详情")
def get_reagent(reagent_id: int, db: Session = Depends(get_db)):
    r = db.query(Reagent).options(joinedload(Reagent.manufacturer), joinedload(Reagent.area))\
        .filter(Reagent.id == reagent_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="试剂不存在")
    stock = db.query(Stock).filter(Stock.reagent_id == reagent_id).first()
    return _to_out(r, stock.quantity if stock else 0)


@router.put("/{reagent_id}", response_model=ReagentOut, summary="更新试剂")
def update_reagent(reagent_id: int, body: ReagentUpdate, db: Session = Depends(get_db),
                   _: User = Depends(get_current_user)):
    r = db.get(Reagent, reagent_id)
    if not r:
        raise HTTPException(status_code=404, detail="试剂不存在")
    if not db.get(Supplier, body.manufacturer_id):
        raise HTTPException(status_code=400, detail="所选生产厂家不存在")
    if not db.get(StorageArea, body.area_id):
        raise HTTPException(status_code=400, detail="所选库区不存在")
    if db.query(Reagent).filter(Reagent.code == body.code, Reagent.id != reagent_id).first():
        raise HTTPException(status_code=400, detail=f"试剂编码「{body.code}」已被其他试剂使用，请更换")
    if body.barcode and db.query(Reagent).filter(Reagent.barcode == body.barcode,
                                                  Reagent.id != reagent_id).first():
        raise HTTPException(status_code=400, detail=f"试剂条码「{body.barcode}」已被其他试剂使用，请更换")
    for k, v in body.model_dump().items():
        setattr(r, k, v)
    db.commit()
    db.refresh(r)
    stock = db.query(Stock).filter(Stock.reagent_id == reagent_id).first()
    return _to_out(r, stock.quantity if stock else 0)


@router.delete("/{reagent_id}", summary="删除试剂")
def delete_reagent(reagent_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    r = db.get(Reagent, reagent_id)
    if not r:
        raise HTTPException(status_code=404, detail="试剂不存在")
    total = db.query(func.coalesce(func.sum(Stock.quantity), 0))\
        .filter(Stock.reagent_id == reagent_id).scalar() or 0
    if total > 0:
        raise HTTPException(status_code=400, detail=f"该试剂库存不为 0（当前 {total:g} {r.unit}），无法删除")
    if db.query(InventoryMovement).filter(InventoryMovement.reagent_id == reagent_id).first():
        raise HTTPException(status_code=400, detail="该试剂存在出入库记录，无法删除")
    db.query(Stock).filter(Stock.reagent_id == reagent_id).delete()
    db.delete(r)
    db.commit()
    return {"ok": True}
