from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from .config import settings
from .database import Base, engine
from .routers import assessments, auth, bills, inventory, purchase_orders, reagent_categories, reagents, stats, storage_areas, suppliers, users
from .seed import init_db


def _migrate() -> None:
    """轻量迁移：给已有表补充新增列（create_all 不会修改已存在的表）"""
    additions = [
        ("inventory_orders", "purchase_order_id", "INT"),
        ("bills", "purchase_order_id", "INT"),
        ("users", "permissions", "TEXT"),
    ]
    with engine.connect() as conn:
        for tbl, col, col_type in additions:
            n = conn.execute(text(
                "SELECT COUNT(*) FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = :t AND COLUMN_NAME = :c"
            ), {"t": tbl, "c": col}).scalar()
            if not n:
                if col_type == "TEXT":
                    conn.execute(text(f"ALTER TABLE `{tbl}` ADD COLUMN `{col}` {col_type} NULL"))
                else:
                    conn.execute(text(
                        f"ALTER TABLE `{tbl}` ADD COLUMN `{col}` {col_type} NULL, "
                        f"ADD INDEX `idx_{tbl}_{col}` (`{col}`)"
                    ))
        conn.commit()


# 建表 + 初始化 + 迁移
Base.metadata.create_all(bind=engine)
_migrate()
init_db()

app = FastAPI(title="试剂管理系统 API", version="1.0.0", description="厂家、试剂品种、出入库、库存管理")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

app.include_router(auth.router, prefix="/api/auth", tags=["认证"])
app.include_router(suppliers.router, prefix="/api", tags=["厂家管理"])
app.include_router(storage_areas.router, prefix="/api", tags=["库区管理"])
app.include_router(reagent_categories.router, prefix="/api", tags=["试剂分类"])
app.include_router(reagents.router, prefix="/api", tags=["试剂管理"])
app.include_router(inventory.router, prefix="/api", tags=["出入库与库存"])
app.include_router(purchase_orders.router, prefix="/api", tags=["采购订单"])
app.include_router(stats.router, prefix="/api", tags=["统计图表"])
app.include_router(bills.router, prefix="/api", tags=["账单管理"])
app.include_router(assessments.router, prefix="/api", tags=["供应商考察评价"])
app.include_router(users.router, prefix="/api", tags=["用户管理"])


@app.get("/api/health", tags=["系统"])
def health():
    return {"status": "ok", "service": "reagent-management-system"}


# ================= 前端静态托管（单端口一体化） =================
# 后端启动后，同时托管前端构建产物，前后端共享一个端口。
# 目录结构：<项目根>/frontend/dist（由 npm run build 生成）
DIST_DIR = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"


@app.get("/spa-status")
def spa_status():
    return {
        "enabled": DIST_DIR.exists(),
        "dist_dir": str(DIST_DIR),
        "index_html": (DIST_DIR / "index.html").exists(),
    }


if DIST_DIR.exists():
    assets_dir = DIST_DIR / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        """SPA 兜底：命中静态文件则返回文件，否则回退 index.html（支持 history 路由）"""
        if full_path:
            file_path = DIST_DIR / full_path
            if file_path.is_file():
                return FileResponse(file_path)
        return FileResponse(DIST_DIR / "index.html")
