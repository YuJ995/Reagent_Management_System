"""初始化：创建默认管理员账号和默认库区"""
import os

from .config import settings
from .database import SessionLocal
from .models import ReagentCategory, StorageArea, User
from .security import hash_password

DEFAULT_AREAS = [
    {"name": "常温库", "code": "CW", "temp_range": "10~30℃", "humidity_range": "35%~75%", "remark": "常温保存试剂"},
    {"name": "冷藏库", "code": "LC", "temp_range": "2~8℃", "humidity_range": "35%~75%", "remark": "冷藏保存试剂"},
    {"name": "冷冻库", "code": "LD", "temp_range": "-20℃以下", "humidity_range": "35%~75%", "remark": "冷冻保存试剂"},
]

DEFAULT_CATEGORIES = ["诊断试剂", "化学试剂", "标准品", "耗材", "其他"]


def init_db() -> None:
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    db = SessionLocal()
    try:
        if not db.query(User).first():
            db.add(User(
                username="admin",
                password_hash=hash_password("admin123"),
                real_name="系统管理员",
                role="admin",
            ))
        if not db.query(StorageArea).first():
            for a in DEFAULT_AREAS:
                db.add(StorageArea(**a))
        if not db.query(ReagentCategory).first():
            for i, name in enumerate(DEFAULT_CATEGORIES):
                db.add(ReagentCategory(name=name, sort_order=i))
        db.commit()
        print("[init] 默认管理员 admin / admin123，默认库区、默认试剂分类已初始化")
    finally:
        db.close()
