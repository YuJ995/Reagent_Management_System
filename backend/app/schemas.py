from datetime import datetime
import json

from pydantic import BaseModel, ConfigDict, Field, field_validator


# ---------- 认证 ----------
class LoginRequest(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    real_name: str
    role: str
    permissions: list[str] = []
    created_at: datetime

    @field_validator("permissions", mode="before")
    @classmethod
    def _parse_permissions(cls, v):
        """数据库存 JSON 字符串，转为列表返回"""
        if isinstance(v, str):
            try:
                data = json.loads(v) if v else []
                return data if isinstance(data, list) else []
            except ValueError:
                return []
        return v or []


class LoginResponse(BaseModel):
    token: str
    user: UserOut


# ---------- 用户管理 ----------
class UserCreate(BaseModel):
    username: str = Field(min_length=2, max_length=50)
    password: str = Field(min_length=6, max_length=100)
    real_name: str = ""
    role: str = "user"
    permissions: list[str] = []  # 可负责模块权限，admin 自动拥有全部


class UserUpdate(BaseModel):
    real_name: str = ""
    role: str = "user"
    password: str = ""  # 留空则不修改密码
    permissions: list[str] | None = None  # None 表示不修改


# ---------- 厂家 ----------
class SupplierCreate(BaseModel):
    name: str
    unified_code: str = ""
    license_number: str = ""
    production_license_number: str = ""
    filing_number: str = ""
    agreement_number: str = ""
    contact_person: str = ""
    contact_phone: str = ""
    address: str = ""
    email: str = ""
    qualification: str = ""
    remark: str = ""


class SupplierUpdate(SupplierCreate):
    pass


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    supplier_id: int
    doc_type: str
    doc_name: str
    file_name: str
    file_size: int
    uploaded_at: datetime


class DocumentRename(BaseModel):
    """更新资质文件名称"""
    doc_name: str = ""


class ReagentDocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    reagent_id: int
    reagent_name: str
    reagent_code: str | None = None
    doc_type: str
    doc_name: str
    file_name: str
    file_size: int
    uploaded_at: datetime


class SupplierOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    unified_code: str
    license_number: str
    production_license_number: str
    filing_number: str
    agreement_number: str
    contact_person: str
    contact_phone: str
    address: str
    email: str
    qualification: str
    remark: str
    created_at: datetime
    documents: list[DocumentOut] = []


class SupplierBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


# ---------- 库区 ----------
class StorageAreaCreate(BaseModel):
    name: str
    code: str = ""
    temp_range: str = ""
    humidity_range: str = ""
    remark: str = ""


class StorageAreaOut(StorageAreaCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int


# ---------- 试剂分类 ----------
class ReagentCategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    sort_order: int = 0
    remark: str = ""


class ReagentCategoryOut(ReagentCategoryCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int


# ---------- 试剂 ----------
class ReagentCreate(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    barcode: str = Field(default="", max_length=100)
    name: str
    spec: str = ""
    cas_no: str = ""
    unit: str = "盒"
    category: str = "诊断试剂"
    manufacturer_id: int
    storage_env: str = "常温"
    area_id: int
    is_medical: bool = True
    min_stock: float = 0
    expiry_alert_days: int = 0
    shelf_life: int = 0
    shelf_life_unit: str = "天"
    remark: str = ""


class ReagentUpdate(ReagentCreate):
    pass


class ReagentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str | None = None
    barcode: str | None = None
    name: str
    spec: str
    cas_no: str
    unit: str
    category: str
    manufacturer_id: int
    manufacturer_name: str = ""
    storage_env: str
    area_id: int
    area_name: str = ""
    is_medical: bool
    min_stock: float
    expiry_alert_days: int = 0
    shelf_life: int
    shelf_life_unit: str
    remark: str
    created_at: datetime
    stock_quantity: float = 0
    expiry_alert_count: int = 0
    expiry_alert_batches: list[dict] = []


# ---------- 出入库 ----------
class StockInCreate(BaseModel):
    reagent_id: int
    quantity: float = Field(gt=0)
    unit_price: float = 0
    supplier_id: int | None = None
    batch_no: str = ""
    production_date: str = ""
    expiry_date: str = ""
    remark: str = ""

    @field_validator('quantity')
    @classmethod
    def quantity_must_be_int(cls, v):
        if v != int(v):
            raise ValueError('数量必须是整数')
        return int(v)


class OrderItemIn(BaseModel):
    """单据明细行"""
    reagent_id: int
    supplier_id: int | None = None
    batch_no: str = ""
    production_date: str = ""
    expiry_date: str = ""
    remark: str = ""
    quantity: float = Field(gt=0)
    unit_price: float = 0

    @field_validator('quantity')
    @classmethod
    def quantity_must_be_int(cls, v):
        if v != int(v):
            raise ValueError('数量必须是整数')
        return int(v)


class StockInOrderCreate(BaseModel):
    """入库单：一单可含多种试剂、同一试剂多个批号；可关联采购订单"""
    supplier_id: int | None = None
    purchase_order_id: int | None = None
    remark: str = ""
    items: list[OrderItemIn] = Field(min_length=1)


class StockOutOrderCreate(BaseModel):
    """出库单：一单可含多种试剂、多个批号"""
    use_dept: str = ""
    receiver: str = ""
    remark: str = ""
    items: list[OrderItemIn] = Field(min_length=1)


class StockReturnOrderCreate(BaseModel):
    """回退单：回退过期试剂（可返厂或销毁）"""
    return_date: str = ""        # 回退日期 YYYY-MM-DD
    return_dest: str = "销毁"    # 回退去向：返厂/销毁
    receiver: str = ""           # 经手人
    remark: str = ""
    items: list[OrderItemIn] = Field(min_length=1)


class StockOutCreate(BaseModel):
    reagent_id: int
    quantity: float = Field(gt=0)
    batch_no: str = ""
    use_dept: str = ""
    remark: str = ""


class MovementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    reagent_id: int
    reagent_name: str = ""
    reagent_spec: str = ""
    move_type: str
    quantity: float
    unit_price: float
    supplier_id: int | None = None
    supplier_name: str = ""
    use_dept: str
    batch_no: str = ""
    production_date: str = ""
    expiry_date: str = ""
    operator_name: str = ""
    move_time: datetime
    remark: str


class StockOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    reagent_id: int
    reagent_name: str = ""
    reagent_spec: str = ""
    quantity: float
    min_stock: float
    alert: bool = False
    updated_at: datetime


# ---------- 采购订单 ----------
class PurchaseOrderItemIn(BaseModel):
    """采购订单明细行"""
    reagent_id: int
    quantity: float = Field(gt=0)
    unit_price: float = 0
    remark: str = ""

    @field_validator('quantity')
    @classmethod
    def quantity_must_be_int(cls, v):
        if v != int(v):
            raise ValueError('数量必须是整数')
        return int(v)


class PurchaseOrderCreate(BaseModel):
    """创建采购订单"""
    supplier_id: int
    order_date: str = ""
    remark: str = ""
    items: list[PurchaseOrderItemIn] = Field(min_length=1)


class PurchaseOrderItemOut(BaseModel):
    id: int
    reagent_id: int
    reagent_name: str = ""
    spec: str = ""
    unit: str = ""
    quantity: float
    unit_price: float
    amount: float
    received_quantity: float = 0
    remark: str = ""


class PurchaseOrderOut(BaseModel):
    id: int
    order_no: str
    supplier_id: int
    supplier_name: str = ""
    order_date: str = ""
    status: str
    total_amount: float
    remark: str = ""
    created_at: datetime
    items: list[PurchaseOrderItemOut] = []


# ---------- 账单管理 ----------
class BillCreate(BaseModel):
    """生成账单：按采购订单生成（一张订单一张账单）"""
    supplier_id: int
    purchase_order_id: int
    remark: str = ""


class BillSettle(BaseModel):
    """结算登记"""
    amount: float = Field(ge=0)
    remark: str = ""


class BillItemBrief(BaseModel):
    """账单关联的入库批次行"""
    id: int
    order_no: str
    in_time: datetime
    reagent_id: int
    reagent_name: str = ""
    spec: str = ""
    unit: str = ""
    batch_no: str = ""
    quantity: float
    unit_price: float
    amount: float


class BillOut(BaseModel):
    id: int
    bill_no: str
    supplier_id: int
    supplier_name: str = ""
    purchase_order_id: int | None = None
    purchase_order_no: str = ""
    item_count: int = 0
    total_quantity: float = 0
    total_amount: float
    settled_amount: float
    unpaid_amount: float = 0
    status: str
    settle_time: datetime | None = None
    remark: str
    created_at: datetime
    items: list[BillItemBrief] = []


# ---------- 供应商考察评价 ----------
class AssessmentItemIn(BaseModel):
    item_no: int
    category: str = ""
    item_name: str = ""
    max_score: float = 0
    score: float = 0
    remark: str = ""


class AssessmentCreate(BaseModel):
    supplier_id: int
    assess_form: str = "file_review"
    assess_date: str = ""
    conclusion: str = ""
    contact_person: str = ""
    contact_phone: str = ""
    fixed_phone: str = ""
    address: str = ""
    company_type: str = ""
    business_scope: str = ""
    assessment_opinion: str = ""
    evaluator: str = ""
    evaluator_date: str = ""
    approval_opinion: str = ""
    approver: str = ""
    approver_date: str = ""
    remark: str = ""
    items: list[AssessmentItemIn] = []


class AssessmentItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    item_no: int
    category: str
    item_name: str
    max_score: float
    score: float
    remark: str


class AssessmentFileOut(BaseModel):
    """考核资质 PDF 附件"""
    id: int
    item_no: int
    cert_name: str
    file_path: str = ""
    file_name: str = ""


class AssessmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    assessment_no: str
    supplier_id: int
    supplier_name: str = ""
    assess_form: str
    assess_date: str
    contact_person: str
    contact_phone: str
    fixed_phone: str
    address: str
    company_type: str
    business_scope: str
    total_score: float
    grade: str
    conclusion: str
    assessment_opinion: str
    evaluator: str
    evaluator_date: str
    approval_opinion: str
    approver: str
    approver_date: str
    remark: str
    created_at: datetime
    updated_at: datetime
    items: list[AssessmentItemOut] = []
    files: list[AssessmentFileOut] = []
