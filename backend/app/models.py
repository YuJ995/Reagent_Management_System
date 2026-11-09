from datetime import datetime
import json

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class User(Base):
    """系统用户"""
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    real_name: Mapped[str] = mapped_column(String(50), default="")
    role: Mapped[str] = mapped_column(String(20), default="admin")
    permissions: Mapped[str] = mapped_column(Text, default="[]", comment="可负责模块权限(JSON数组)，admin 忽略")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    @property
    def permission_list(self) -> list[str]:
        """解析 permissions JSON 为列表"""
        try:
            data = json.loads(self.permissions or "[]")
            return data if isinstance(data, list) else []
        except (ValueError, TypeError):
            return []


class Supplier(Base):
    """厂家 / 供应商信息"""
    __tablename__ = "suppliers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), index=True, comment="厂家名称")
    unified_code: Mapped[str] = mapped_column(String(50), default="", comment="统一社会信用代码")
    license_number: Mapped[str] = mapped_column(String(100), default="", comment="医疗器械经营许可证编号")
    production_license_number: Mapped[str] = mapped_column(String(100), default="", comment="生产许可证编号")
    filing_number: Mapped[str] = mapped_column(String(100), default="", comment="备案凭证编号")
    agreement_number: Mapped[str] = mapped_column(String(100), default="", comment="质量保证协议编号")
    contact_person: Mapped[str] = mapped_column(String(50), default="", comment="联系人")
    contact_phone: Mapped[str] = mapped_column(String(30), default="", comment="联系电话")
    address: Mapped[str] = mapped_column(String(300), default="", comment="地址")
    email: Mapped[str] = mapped_column(String(100), default="", comment="邮箱")
    qualification: Mapped[str] = mapped_column(Text, default="", comment="资质情况说明")
    remark: Mapped[str] = mapped_column(Text, default="", comment="备注")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    documents: Mapped[list["SupplierDocument"]] = relationship(
        back_populates="supplier", cascade="all, delete-orphan"
    )


class SupplierDocument(Base):
    """厂家资质文件（营业执照、生产/经营许可证、备案凭证等 PDF）"""
    __tablename__ = "supplier_documents"

    DOC_TYPES = ["营业执照", "生产许可证", "经营许可证", "备案凭证", "质量保证协议", "销售授权书", "其他"]

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id", ondelete="CASCADE"), index=True)
    doc_type: Mapped[str] = mapped_column(String(50), default="其他", comment="文件类型")
    doc_name: Mapped[str] = mapped_column(String(200), default="", comment="文件名称")
    file_name: Mapped[str] = mapped_column(String(200), comment="原始文件名")
    file_path: Mapped[str] = mapped_column(String(300), comment="存储相对路径")
    file_size: Mapped[int] = mapped_column(Integer, default=0, comment="文件大小(字节)")
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    supplier: Mapped["Supplier"] = relationship(back_populates="documents")


class StorageArea(Base):
    """库区"""
    __tablename__ = "storage_areas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, comment="库区名称")
    code: Mapped[str] = mapped_column(String(50), default="", comment="库区编号")
    temp_range: Mapped[str] = mapped_column(String(50), default="", comment="温度要求")
    humidity_range: Mapped[str] = mapped_column(String(50), default="", comment="湿度要求")
    remark: Mapped[str] = mapped_column(String(300), default="", comment="备注")


class ReagentCategory(Base):
    """试剂分类（试剂.category 存分类名称，此处维护可用分类）"""
    __tablename__ = "reagent_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, comment="分类名称")
    sort_order: Mapped[int] = mapped_column(Integer, default=0, comment="排序号")
    remark: Mapped[str] = mapped_column(String(300), default="", comment="备注")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Reagent(Base):
    """试剂品种信息"""
    __tablename__ = "reagents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str | None] = mapped_column(String(50), unique=True, nullable=True, comment="试剂编码(唯一，区分同名不同规格)")
    barcode: Mapped[str | None] = mapped_column(String(100), unique=True, nullable=True, comment="试剂条码(唯一，用于扫码出入库)")
    name: Mapped[str] = mapped_column(String(200), index=True, comment="试剂名称")
    spec: Mapped[str] = mapped_column(String(100), default="", comment="规格型号")
    cas_no: Mapped[str] = mapped_column(String(50), default="", comment="CAS号")
    unit: Mapped[str] = mapped_column(String(20), default="盒", comment="计量单位")
    category: Mapped[str] = mapped_column(String(50), default="诊断试剂", comment="试剂分类")
    manufacturer_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"), index=True, comment="生产厂家")
    storage_env: Mapped[str] = mapped_column(String(50), default="常温", comment="存放环境要求")
    area_id: Mapped[int] = mapped_column(ForeignKey("storage_areas.id"), index=True, comment="存放库区")
    is_medical: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否医疗器械")
    min_stock: Mapped[int] = mapped_column(Integer, default=0, comment="库存预警下限")
    expiry_alert_days: Mapped[int] = mapped_column(Integer, default=0, comment="有效期预警天数(剩余天数小于该值在仪表盘预警，0=不预警)")
    shelf_life: Mapped[int] = mapped_column(Integer, default=0, comment="保质期数值")
    shelf_life_unit: Mapped[str] = mapped_column(String(10), default="天", comment="保质期单位(天/月/年)")
    remark: Mapped[str] = mapped_column(Text, default="", comment="备注")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    manufacturer: Mapped["Supplier"] = relationship()
    area: Mapped["StorageArea"] = relationship()
    documents: Mapped[list["ReagentDocument"]] = relationship(
        back_populates="reagent", cascade="all, delete-orphan"
    )


class ReagentDocument(Base):
    """试剂品种材料（说明书、医疗器械注册证、质检报告、外包装图片等 PDF）"""
    __tablename__ = "reagent_documents"

    DOC_TYPES = ["说明书", "医疗器械注册证", "质检报告", "外包装图片"]

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reagent_id: Mapped[int] = mapped_column(ForeignKey("reagents.id", ondelete="CASCADE"), index=True)
    doc_type: Mapped[str] = mapped_column(String(50), default="其他", comment="文件类型")
    doc_name: Mapped[str] = mapped_column(String(200), default="", comment="文件名称")
    file_name: Mapped[str] = mapped_column(String(200), comment="原始文件名")
    file_path: Mapped[str] = mapped_column(String(300), comment="存储相对路径")
    file_size: Mapped[int] = mapped_column(Integer, default=0, comment="文件大小(字节)")
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    reagent: Mapped["Reagent"] = relationship(back_populates="documents")


class InventoryMovement(Base):
    """出入库记录"""
    __tablename__ = "inventory_movements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reagent_id: Mapped[int] = mapped_column(ForeignKey("reagents.id"), index=True, comment="试剂")
    move_type: Mapped[str] = mapped_column(String(10), comment="in-入库 / out-出库")
    quantity: Mapped[float] = mapped_column(Float, comment="数量")
    unit_price: Mapped[float] = mapped_column(Float, default=0, comment="单价")
    supplier_id: Mapped[int | None] = mapped_column(ForeignKey("suppliers.id"), nullable=True, comment="入库来源厂家")
    use_dept: Mapped[str] = mapped_column(String(100), default="", comment="出库去向科室/用途")
    batch_no: Mapped[str] = mapped_column(String(100), default="", comment="批号")
    production_date: Mapped[str] = mapped_column(String(20), default="", comment="生产日期(YYYY-MM-DD)")
    expiry_date: Mapped[str] = mapped_column(String(20), default="", comment="有效期至(YYYY-MM-DD)")
    operator_id: Mapped[int] = mapped_column(ForeignKey("users.id"), comment="操作人")
    move_time: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, index=True)
    remark: Mapped[str] = mapped_column(Text, default="", comment="备注")

    reagent: Mapped["Reagent"] = relationship()
    supplier: Mapped["Supplier"] = relationship()
    operator: Mapped["User"] = relationship()


class InventoryOrder(Base):
    """出入库单据（一单可含多种试剂、多个批号）"""
    __tablename__ = "inventory_orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_no: Mapped[str] = mapped_column(String(30), unique=True, index=True, comment="单号")
    move_type: Mapped[str] = mapped_column(String(10), comment="in-入库单 / out-出库单 / return-回退单")
    supplier_id: Mapped[int | None] = mapped_column(ForeignKey("suppliers.id"), nullable=True, comment="入库来源厂家")
    purchase_order_id: Mapped[int | None] = mapped_column(
        ForeignKey("purchase_orders.id"), nullable=True, index=True, comment="关联采购订单")
    use_dept: Mapped[str] = mapped_column(String(100), default="", comment="出库去向科室/用途 / 回退去向")
    receiver: Mapped[str] = mapped_column(String(100), default="", comment="出库领用人 / 回退经手人")
    return_date: Mapped[str] = mapped_column(String(10), default="", comment="回退日期(YYYY-MM-DD)")
    return_dest: Mapped[str] = mapped_column(String(50), default="", comment="回退去向：返厂/销毁")
    total_quantity: Mapped[float] = mapped_column(Float, default=0, comment="总数量")
    total_amount: Mapped[float] = mapped_column(Float, default=0, comment="总金额")
    operator_id: Mapped[int] = mapped_column(ForeignKey("users.id"), comment="操作人")
    remark: Mapped[str] = mapped_column(Text, default="", comment="备注")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, index=True)

    operator: Mapped["User"] = relationship()
    supplier: Mapped["Supplier"] = relationship()
    purchase_order: Mapped["PurchaseOrder"] = relationship(back_populates="in_orders")
    items: Mapped[list["InventoryOrderItem"]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )


class InventoryOrderItem(Base):
    """出入库单据明细"""
    __tablename__ = "inventory_order_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("inventory_orders.id"), index=True, comment="单据")
    reagent_id: Mapped[int] = mapped_column(ForeignKey("reagents.id"), index=True, comment="试剂")
    supplier_id: Mapped[int | None] = mapped_column(ForeignKey("suppliers.id"), nullable=True, comment="明细行来源厂家")
    batch_no: Mapped[str] = mapped_column(String(100), default="", comment="批号")
    production_date: Mapped[str] = mapped_column(String(20), default="", comment="生产日期")
    expiry_date: Mapped[str] = mapped_column(String(20), default="", comment="有效期至")
    quantity: Mapped[float] = mapped_column(Float, comment="数量")
    unit_price: Mapped[float] = mapped_column(Float, default=0, comment="单价")
    amount: Mapped[float] = mapped_column(Float, default=0, comment="金额")
    remark: Mapped[str] = mapped_column(String(200), default="", comment="备注")

    order: Mapped["InventoryOrder"] = relationship(back_populates="items")
    reagent: Mapped["Reagent"] = relationship()
    supplier: Mapped["Supplier"] = relationship()


class Stock(Base):
    """库存（按 试剂+批号 记录，同一试剂可有多个批次）"""
    __tablename__ = "stock"
    __table_args__ = (UniqueConstraint("reagent_id", "batch_no", name="uq_reagent_batch"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reagent_id: Mapped[int] = mapped_column(ForeignKey("reagents.id"), index=True, comment="试剂")
    batch_no: Mapped[str] = mapped_column(String(100), default="", comment="批号")
    production_date: Mapped[str] = mapped_column(String(20), default="", comment="生产日期")
    expiry_date: Mapped[str] = mapped_column(String(20), default="", comment="有效期至")
    quantity: Mapped[float] = mapped_column(Float, default=0, comment="该批号当前库存数量")
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    reagent: Mapped["Reagent"] = relationship()


class PurchaseOrder(Base):
    """采购订单（手动创建，入库时关联；账单按订单结算，一张订单一张账单）"""
    __tablename__ = "purchase_orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_no: Mapped[str] = mapped_column(String(30), unique=True, index=True, comment="订单号")
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"), index=True, comment="厂家")
    order_date: Mapped[str] = mapped_column(String(10), default="", comment="订单日期(YYYY-MM-DD)")
    status: Mapped[str] = mapped_column(String(20), default="open",
                                        comment="open-待入库/partial-部分入库/done-已入库完成")
    total_amount: Mapped[float] = mapped_column(Float, default=0, comment="订单总金额")
    remark: Mapped[str] = mapped_column(Text, default="", comment="备注")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    supplier: Mapped["Supplier"] = relationship()
    items: Mapped[list["PurchaseOrderItem"]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )
    in_orders: Mapped[list["InventoryOrder"]] = relationship(back_populates="purchase_order")
    bills: Mapped[list["Bill"]] = relationship(back_populates="purchase_order")


class PurchaseOrderItem(Base):
    """采购订单明细"""
    __tablename__ = "purchase_order_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("purchase_orders.id"), index=True, comment="订单")
    reagent_id: Mapped[int] = mapped_column(ForeignKey("reagents.id"), index=True, comment="试剂")
    quantity: Mapped[float] = mapped_column(Float, comment="采购数量")
    unit_price: Mapped[float] = mapped_column(Float, default=0, comment="单价")
    amount: Mapped[float] = mapped_column(Float, default=0, comment="金额")
    received_quantity: Mapped[float] = mapped_column(Float, default=0, comment="已入库数量")
    remark: Mapped[str] = mapped_column(String(200), default="", comment="备注")

    order: Mapped["PurchaseOrder"] = relationship(back_populates="items")
    reagent: Mapped["Reagent"] = relationship()


class Bill(Base):
    """采购账单（按 采购订单 生成，一张订单一张账单；一张账单可含多个入库批次行）"""
    __tablename__ = "bills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bill_no: Mapped[str] = mapped_column(String(30), unique=True, index=True, comment="账单号")
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"), index=True, comment="厂家")
    purchase_order_id: Mapped[int | None] = mapped_column(
        ForeignKey("purchase_orders.id"), nullable=True, index=True, comment="采购订单")
    total_amount: Mapped[float] = mapped_column(Float, default=0, comment="账单总金额")
    settled_amount: Mapped[float] = mapped_column(Float, default=0, comment="已结算金额")
    status: Mapped[str] = mapped_column(String(20), default="unsettled", comment="unsettled-未结/partial-部分结算/settled-已结")
    settle_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, comment="结清时间")
    remark: Mapped[str] = mapped_column(Text, default="", comment="备注")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    supplier: Mapped["Supplier"] = relationship()
    purchase_order: Mapped["PurchaseOrder"] = relationship(back_populates="bills")
    items: Mapped[list["InventoryOrderItem"]] = relationship(secondary="bill_orders", backref="bills")


class BillOrder(Base):
    """账单关联的入库批次行"""
    __tablename__ = "bill_orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bill_id: Mapped[int] = mapped_column(ForeignKey("bills.id", ondelete="CASCADE"), index=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("inventory_order_items.id", ondelete="CASCADE"), index=True)


class SupplierAssessment(Base):
    """供应商考察评价（考核记录主表）"""
    __tablename__ = "supplier_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    assessment_no: Mapped[str] = mapped_column(String(30), unique=True, index=True, comment="考核编号")
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"), index=True, comment="被考核厂家")
    assess_form: Mapped[str] = mapped_column(String(20), default="file_review",
                                             comment="考核形式：file_review-文件审核/site_visit-现场考察")
    assess_date: Mapped[str] = mapped_column(String(10), default="", comment="考核日期(YYYY-MM-DD)")
    # 基本信息快照（来自厂家，可调整）
    contact_person: Mapped[str] = mapped_column(String(50), default="", comment="联系人")
    contact_phone: Mapped[str] = mapped_column(String(30), default="", comment="移动电话")
    fixed_phone: Mapped[str] = mapped_column(String(30), default="", comment="固定电话")
    address: Mapped[str] = mapped_column(String(300), default="", comment="地址")
    company_type: Mapped[str] = mapped_column(String(30), default="", comment="公司性质")
    business_scope: Mapped[str] = mapped_column(String(300), default="", comment="经营范围")
    # 评分与结论
    total_score: Mapped[float] = mapped_column(Float, default=0, comment="总分")
    grade: Mapped[str] = mapped_column(String(2), default="", comment="等级：A/B/C")
    conclusion: Mapped[str] = mapped_column(String(30), default="", comment="结论：qualified-合格/reevaluate-需评估/unqualified-不合格")
    assessment_opinion: Mapped[str] = mapped_column(Text, default="", comment="评价综合意见")
    evaluator: Mapped[str] = mapped_column(String(50), default="", comment="评价人签字")
    evaluator_date: Mapped[str] = mapped_column(String(10), default="", comment="评价日期(YYYY-MM-DD)")
    approval_opinion: Mapped[str] = mapped_column(Text, default="", comment="审批意见")
    approver: Mapped[str] = mapped_column(String(50), default="", comment="质量负责人签字")
    approver_date: Mapped[str] = mapped_column(String(10), default="", comment="审批日期(YYYY-MM-DD)")
    remark: Mapped[str] = mapped_column(Text, default="", comment="备注")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    supplier: Mapped["Supplier"] = relationship()
    items: Mapped[list["AssessmentItem"]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan"
    )


class AssessmentItem(Base):
    """考核条目得分（按 考核表模板 预置 13 条）"""
    __tablename__ = "assessment_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("supplier_assessments.id", ondelete="CASCADE"), index=True)
    item_no: Mapped[int] = mapped_column(Integer, default=0, comment="序号")
    category: Mapped[str] = mapped_column(String(30), default="", comment="分类：通用内容/文件审核内容/现场考察内容")
    item_name: Mapped[str] = mapped_column(String(200), default="", comment="条目名称")
    max_score: Mapped[float] = mapped_column(Float, default=0, comment="满分")
    score: Mapped[float] = mapped_column(Float, default=0, comment="得分")
    remark: Mapped[str] = mapped_column(String(300), default="", comment="备注/勾选证件等")

    assessment: Mapped["SupplierAssessment"] = relationship(back_populates="items")


class AssessmentFile(Base):
    """考核条目上传的资质 PDF 附件（每项证件一个附件）"""
    __tablename__ = "assessment_files"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("supplier_assessments.id", ondelete="CASCADE"), index=True)
    item_no: Mapped[int] = mapped_column(Integer, default=0, comment="所属条目序号（证件齐全情况为1）")
    cert_name: Mapped[str] = mapped_column(String(200), default="", comment="证件名称")
    file_path: Mapped[str] = mapped_column(String(300), default="", comment="PDF附件路径")
    file_name: Mapped[str] = mapped_column(String(200), default="", comment="原始文件名")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    assessment: Mapped["SupplierAssessment"] = relationship()