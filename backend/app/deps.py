from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .database import get_db
from .models import User
from .security import decode_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="未登录")
    payload = decode_token(credentials.credentials)
    if not payload or "sub" not in payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="登录已过期，请重新登录")
    user = db.get(User, int(payload["sub"]))
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户不存在")
    return user


# 写操作权限映射：请求路径前缀 → 模块权限 key（读取 GET 不拦截，跨模块下拉/文件预览需要）
WRITE_PERMISSION_PREFIXES = [
    ("/api/suppliers", "suppliers"),
    ("/api/reagents", "reagents"),
    ("/api/reagent-categories", "reagent-categories"),
    ("/api/storage-areas", "storage-areas"),
    ("/api/purchase-orders", "purchase-orders"),
    ("/api/bills", "bills"),
    ("/api/assessments", "assessments"),
    ("/api/inventory/orders/in", "stock-in"),
    ("/api/inventory/orders/out", "stock-out"),
    ("/api/inventory/orders/return", "stock-return"),
    ("/api/inventory/in", "stock-in"),
    ("/api/inventory/out", "stock-out"),
]


def enforce_module_permission(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> None:
    """模块权限拦截：普通员工只能对已分配权限的模块执行写操作，admin 全部放行"""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="未登录")
    payload = decode_token(credentials.credentials)
    if not payload or "sub" not in payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="登录已过期，请重新登录")
    user = db.get(User, int(payload["sub"]))
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户不存在")
    if user.role == "admin":
        return
    path = request.url.path
    for prefix, perm in WRITE_PERMISSION_PREFIXES:
        if path.startswith(prefix):
            if perm not in user.permission_list:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="无该模块的操作权限，请联系管理员在用户管理中配置",
                )
            return
