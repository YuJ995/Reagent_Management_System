from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import enforce_module_permission, get_current_user
from ..models import Reagent, ReagentCategory, User
from ..schemas import ReagentCategoryCreate, ReagentCategoryOut

router = APIRouter(prefix="/reagent-categories", tags=["试剂分类"], dependencies=[Depends(enforce_module_permission)])


@router.get("", response_model=list[ReagentCategoryOut], summary="分类列表")
def list_categories(db: Session = Depends(get_db)):
    return db.query(ReagentCategory).order_by(ReagentCategory.sort_order, ReagentCategory.id).all()


@router.post("", response_model=ReagentCategoryOut, summary="新增分类")
def create_category(body: ReagentCategoryCreate, db: Session = Depends(get_db),
                    _: User = Depends(get_current_user)):
    if db.query(ReagentCategory).filter(ReagentCategory.name == body.name).first():
        raise HTTPException(status_code=400, detail="分类名称已存在")
    cat = ReagentCategory(**body.model_dump())
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


@router.put("/{category_id}", response_model=ReagentCategoryOut, summary="更新分类")
def update_category(category_id: int, body: ReagentCategoryCreate, db: Session = Depends(get_db),
                    _: User = Depends(get_current_user)):
    cat = db.get(ReagentCategory, category_id)
    if not cat:
        raise HTTPException(status_code=404, detail="分类不存在")
    if db.query(ReagentCategory).filter(ReagentCategory.name == body.name,
                                        ReagentCategory.id != category_id).first():
        raise HTTPException(status_code=400, detail="分类名称已存在")
    old_name = cat.name
    for k, v in body.model_dump().items():
        setattr(cat, k, v)
    # 若改名，同步更新已引用该分类的试剂
    if body.name != old_name:
        for r in db.query(Reagent).filter(Reagent.category == old_name).all():
            r.category = body.name
    db.commit()
    db.refresh(cat)
    return cat


@router.delete("/{category_id}", summary="删除分类")
def delete_category(category_id: int, db: Session = Depends(get_db),
                    _: User = Depends(get_current_user)):
    cat = db.get(ReagentCategory, category_id)
    if not cat:
        raise HTTPException(status_code=404, detail="分类不存在")
    if db.query(Reagent).filter(Reagent.category == cat.name).first():
        raise HTTPException(status_code=400, detail=f"存在试剂使用分类「{cat.name}」，无法删除")
    db.delete(cat)
    db.commit()
    return {"ok": True}
