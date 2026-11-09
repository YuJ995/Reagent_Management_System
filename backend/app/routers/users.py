import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import enforce_module_permission, get_current_user
from ..models import InventoryMovement, InventoryOrder, User
from ..schemas import UserCreate, UserOut, UserUpdate
from ..security import hash_password

router = APIRouter(prefix="/users", tags=["用户管理"], dependencies=[Depends(enforce_module_permission)])

ROLES = ("admin", "user")


def _require_admin(user: User) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="仅管理员可进行用户管理")
    return user


@router.get("", response_model=list[UserOut], summary="用户列表")
def list_users(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    # 普通用户只能看到自己，管理员可见全部
    q = db.query(User)
    if user.role != "admin":
        q = q.filter(User.id == user.id)
    return q.order_by(User.id).all()


@router.post("", response_model=UserOut, summary="新增用户")
def create_user(body: UserCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _require_admin(user)
    if db.query(User).filter(User.username == body.username).first():
        raise HTTPException(status_code=400, detail="用户名已存在")
    role = body.role if body.role in ROLES else "user"
    u = User(username=body.username, password_hash=hash_password(body.password),
             real_name=body.real_name or "", role=role,
             permissions=json.dumps(body.permissions or []))
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


@router.put("/{user_id}", response_model=UserOut, summary="修改用户")
def update_user(user_id: int, body: UserUpdate, db: Session = Depends(get_db),
                user: User = Depends(get_current_user)):
    if user.role != "admin":
        # 普通用户只能修改自己的密码，姓名/角色不可修改，也不可修改他人
        if user_id != user.id:
            raise HTTPException(status_code=403, detail="仅能修改自己的密码")
        u = user
    else:
        u = db.get(User, user_id)
        if not u:
            raise HTTPException(status_code=404, detail="用户不存在")
        u.real_name = body.real_name or ""
        if body.role in ROLES:
            u.role = body.role
        if body.permissions is not None:
            u.permissions = json.dumps(body.permissions)
    if body.password:
        if len(body.password) < 6:
            raise HTTPException(status_code=400, detail="密码长度不能少于 6 位")
        u.password_hash = hash_password(body.password)
    db.commit()
    db.refresh(u)
    return u


@router.delete("/{user_id}", summary="删除用户")
def delete_user(user_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _require_admin(user)
    if user_id == user.id:
        raise HTTPException(status_code=400, detail="不能删除当前登录用户")
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(status_code=404, detail="用户不存在")
    if db.query(InventoryOrder).filter(InventoryOrder.operator_id == user_id).first() or \
            db.query(InventoryMovement).filter(InventoryMovement.operator_id == user_id).first():
        raise HTTPException(status_code=400, detail="该用户已有出入库/单据记录，无法删除")
    db.delete(u)
    db.commit()
    return {"ok": True}
