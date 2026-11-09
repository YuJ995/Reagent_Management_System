import io
import os
import uuid
import zipfile

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import enforce_module_permission, get_current_user
from ..models import Reagent, Supplier, SupplierDocument, User
from ..schemas import DocumentOut, DocumentRename, SupplierCreate, SupplierOut, SupplierUpdate

router = APIRouter(prefix="/suppliers", tags=["厂家管理"], dependencies=[Depends(enforce_module_permission)])


def _save_upload(file: UploadFile) -> str:
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in settings.ALLOWED_EXT:
        raise HTTPException(status_code=400, detail=f"不支持的文件类型 {ext}，仅支持 PDF/JPG/PNG")
    rel_dir = os.path.join(settings.UPLOAD_DIR, "suppliers")
    os.makedirs(rel_dir, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{ext}"
    path = os.path.join(rel_dir, filename)
    with open(path, "wb") as f:
        f.write(file.file.read())
    return os.path.join("suppliers", filename)


@router.get("", response_model=list[SupplierOut], summary="厂家列表")
def list_suppliers(keyword: str = "", db: Session = Depends(get_db)):
    q = db.query(Supplier)
    if keyword:
        like = f"%{keyword}%"
        q = q.filter(or_(Supplier.name.like(like), Supplier.unified_code.like(like),
                         Supplier.contact_person.like(like)))
    return q.order_by(Supplier.id.desc()).all()


@router.post("", response_model=SupplierOut, summary="新增厂家")
def create_supplier(body: SupplierCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    sup = Supplier(**body.model_dump())
    db.add(sup)
    db.commit()
    db.refresh(sup)
    return sup


@router.get("/{supplier_id}", response_model=SupplierOut, summary="厂家详情")
def get_supplier(supplier_id: int, db: Session = Depends(get_db)):
    sup = db.get(Supplier, supplier_id)
    if not sup:
        raise HTTPException(status_code=404, detail="厂家不存在")
    return sup


@router.put("/{supplier_id}", response_model=SupplierOut, summary="更新厂家")
def update_supplier(supplier_id: int, body: SupplierUpdate, db: Session = Depends(get_db),
                    _: User = Depends(get_current_user)):
    sup = db.get(Supplier, supplier_id)
    if not sup:
        raise HTTPException(status_code=404, detail="厂家不存在")
    for k, v in body.model_dump().items():
        setattr(sup, k, v)
    db.commit()
    db.refresh(sup)
    return sup


@router.delete("/{supplier_id}", summary="删除厂家")
def delete_supplier(supplier_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    sup = db.get(Supplier, supplier_id)
    if not sup:
        raise HTTPException(status_code=404, detail="厂家不存在")
    if db.query(Reagent).filter(Reagent.manufacturer_id == supplier_id).first():
        raise HTTPException(status_code=400, detail="该厂家下存在试剂，无法删除")
    # 删除物理文件
    for doc in sup.documents:
        _remove_doc_file(doc.file_path)
    db.delete(sup)
    db.commit()
    return {"ok": True}


# ---------- 资质文件 ----------
@router.get("/{supplier_id}/documents", response_model=list[DocumentOut], summary="厂家资质文件列表")
def list_documents(supplier_id: int, db: Session = Depends(get_db)):
    return db.query(SupplierDocument).filter(SupplierDocument.supplier_id == supplier_id)\
        .order_by(SupplierDocument.id.desc()).all()


@router.post("/{supplier_id}/documents", response_model=DocumentOut, summary="上传资质文件")
def upload_document(supplier_id: int, file: UploadFile = File(...),
                    doc_type: str = Form("其他"), doc_name: str = Form(""),
                    replace: bool = Form(False),
                    db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    if not db.get(Supplier, supplier_id):
        raise HTTPException(status_code=404, detail="厂家不存在")
    if not doc_name:
        doc_name = file.filename or "资质文件"
    doc_type = doc_type if doc_type else "其他"
    if replace:
        # 覆盖：删除该厂家同类型的旧资质文件后保存新文件
        for old in db.query(SupplierDocument).filter(
            SupplierDocument.supplier_id == supplier_id,
            SupplierDocument.doc_type == doc_type,
        ).all():
            _remove_doc_file(old.file_path)
            db.delete(old)
        db.flush()
    rel_path = _save_upload(file)
    doc = SupplierDocument(
        supplier_id=supplier_id,
        doc_type=doc_type,
        doc_name=doc_name,
        file_name=file.filename or doc_name,
        file_path=rel_path,
        file_size=os.path.getsize(os.path.join(settings.UPLOAD_DIR, rel_path)),
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def _remove_doc_file(rel_path: str):
    try:
        os.remove(os.path.join(settings.UPLOAD_DIR, rel_path))
    except OSError:
        pass


@router.delete("/documents/{doc_id}", summary="删除资质文件")
def delete_document(doc_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    doc = db.get(SupplierDocument, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文件不存在")
    _remove_doc_file(doc.file_path)
    db.delete(doc)
    db.commit()
    return {"ok": True}


@router.put("/documents/{doc_id}", response_model=DocumentOut, summary="更新资质文件名称")
def update_document_name(doc_id: int, body: DocumentRename, db: Session = Depends(get_db),
                         _: User = Depends(get_current_user)):
    doc = db.get(SupplierDocument, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文件不存在")
    doc.doc_name = body.doc_name.strip()
    db.commit()
    db.refresh(doc)
    return doc


@router.get("/documents/{doc_id}/file", summary="下载/预览资质文件")
def download_document(doc_id: int, db: Session = Depends(get_db)):
    doc = db.get(SupplierDocument, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文件不存在")
    path = os.path.join(settings.UPLOAD_DIR, doc.file_path)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="文件已丢失")
    return FileResponse(path, filename=doc.file_name)


@router.get("/{supplier_id}/materials/export", summary="导出供应商材料(资质文件+清单zip)")
def export_materials(supplier_id: int, db: Session = Depends(get_db)):
    sup = db.get(Supplier, supplier_id)
    if not sup:
        raise HTTPException(status_code=404, detail="厂家不存在")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        # 材料清单
        lines = [
            f"供应商材料清单",
            "=" * 40,
            f"供应商名称：{sup.name}",
            f"统一社会信用代码：{sup.unified_code or '—'}",
            f"医疗器械经营许可证号：{sup.license_number or '—'}",
            f"联系人：{sup.contact_person or '—'}",
            f"联系电话：{sup.contact_phone or '—'}",
            f"地址：{sup.address or '—'}",
            f"资质情况：{sup.qualification or '—'}",
            f"材料文件数：{len(sup.documents)}",
            "=" * 40,
            "文件列表：",
        ]
        for i, doc in enumerate(sup.documents, 1):
            lines.append(f"{i}. [{doc.doc_type}] {doc.doc_name} ({doc.file_name})")
        zf.writestr("供应商材料清单.txt", "\n".join(lines), compress_type=zipfile.ZIP_DEFLATED)
        # 资质 PDF
        for doc in sup.documents:
            path = os.path.join(settings.UPLOAD_DIR, doc.file_path)
            if os.path.exists(path):
                arcname = f"{doc.doc_type}_{doc.file_name}"
                zf.write(path, arcname)
    buf.seek(0)
    return FileResponse(
        io.BytesIO(buf.getvalue()),
        media_type="application/zip",
        filename=f"{sup.name}_供应商材料.zip",
    )
