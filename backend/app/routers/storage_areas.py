from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import enforce_module_permission, get_current_user
from ..models import Reagent, StorageArea, User
from ..schemas import StorageAreaCreate, StorageAreaOut

router = APIRouter(prefix="/storage-areas", tags=["库区管理"], dependencies=[Depends(enforce_module_permission)])


@router.get("", response_model=list[StorageAreaOut], summary="库区列表")
def list_areas(db: Session = Depends(get_db)):
    return db.query(StorageArea).order_by(StorageArea.id).all()


@router.post("", response_model=StorageAreaOut, summary="新增库区")
def create_area(body: StorageAreaCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    if db.query(StorageArea).filter(StorageArea.name == body.name).first():
        raise HTTPException(status_code=400, detail="库区名称已存在")
    area = StorageArea(**body.model_dump())
    db.add(area)
    db.commit()
    db.refresh(area)
    return area


@router.put("/{area_id}", response_model=StorageAreaOut, summary="更新库区")
def update_area(area_id: int, body: StorageAreaCreate, db: Session = Depends(get_db),
                _: User = Depends(get_current_user)):
    area = db.get(StorageArea, area_id)
    if not area:
        raise HTTPException(status_code=404, detail="库区不存在")
    for k, v in body.model_dump().items():
        setattr(area, k, v)
    db.commit()
    db.refresh(area)
    return area


@router.delete("/{area_id}", summary="删除库区")
def delete_area(area_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    if db.query(Reagent).filter(Reagent.area_id == area_id).first():
        raise HTTPException(status_code=400, detail="该库区下存在试剂，无法删除")
    area = db.get(StorageArea, area_id)
    if not area:
        raise HTTPException(status_code=404, detail="库区不存在")
    db.delete(area)
    db.commit()
    return {"ok": True}
