import os
from datetime import datetime
from io import BytesIO
from urllib.parse import quote

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..config import BASE_DIR, settings
from ..database import SessionLocal, get_db
from ..deps import enforce_module_permission, get_current_user
from ..models import AssessmentFile, AssessmentItem, Supplier, SupplierAssessment, User
from ..schemas import AssessmentCreate, AssessmentOut

router = APIRouter(prefix="/assessments", tags=["供应商考察评价"], dependencies=[Depends(enforce_module_permission)])

# 考核条目模板（与供应商考核评价表一致）
# (no, 分类, 条目名称, 详细内容说明, 满分)
ITEM_TEMPLATE = [
    (1, "通用内容（必填）", "1、证件齐全情况", "证件齐全情况", 50),
    (2, "文件审核内容", "2、营业额、资金实力", "供应商最近三年的营业额情况，财务状况稳定。", 30),
    (3, "文件审核内容", "3、价格竞争力、支付方式", "行业内价格水平、支付方式符合公司要求情况。", 10),
    (4, "文件审核内容", "4、售后服务到位", "售后服务到位。", 10),
    (5, "现场考察内容", "5、质量管理体系健全", "质量管理体系健全。", 10),
    (6, "现场考察内容", "6、安全管理体系健全", "安全管理体系健全。", 5),
    (7, "现场考察内容", "7、厂区和办公区的整洁有序性", "厂区和办公区的整洁有序性。", 5),
    (8, "现场考察内容", "8、人员管理情况，配备足够的人员", "人员管理情况，配备足够的人员。", 5),
    (9, "现场考察内容", "9、业务管理流程清晰", "业务管理流程清晰。", 5),
    (10, "现场考察内容", "10、物料管理规范情况", "物料管理规范情况。", 5),
    (11, "现场考察内容", "11、设备配备情况", "设备配备情况。", 5),
    (12, "现场考察内容", "12、生产能力满足采购需求情况", "生产能力满足采购需求情况。", 5),
    (13, "现场考察内容", "13、生产的产品是否对生态环境造成污染，是否低碳、环保、节能、清洁，并通过相关审计或认证取得证书",
         "生产的产品是否对生态环境造成污染，是否低碳、环保、节能、清洁，并通过相关审计或认证取得证书。", 5),
]

# 评分模式：通用内容（必填）必选，文件审核 / 现场考察 二选一，各自满分 100
FILE_REVIEW_NO = {1, 2, 3, 4}   # 通用内容 + 文件审核内容
SITE_VISIT_NO = {1, 5, 6, 7, 8, 9, 10, 11, 12, 13}  # 通用内容 + 现场考察内容


def _form_group(form: str) -> set[int]:
    return SITE_VISIT_NO if form == "site_visit" else FILE_REVIEW_NO

# 证件齐全情况清单（勾选式，共 12 项）
CERT_LIST = [
    "营业执照复印件",
    "开户许可证复印件（如果有，请提供）",
    "法人身份证复印件",
    "法人的公司授权证明原件或复印件",
    "联系人身份证复印件",
    "联系人的公司授权证明原件或复印件",
    "品牌代理证明复印件（如果有，请提供）",
    "授权经营证书复印件（如果有，请提供）",
    "资质证书复印件（如ISO等）（如果有，请提供）",
    "关联公司证明原件或复印件（如果有，请提供）",
    "安全生产标准化证书复印件（如果有，请提供）",
    "其他",
]

# PDF 条目展示文案（按参考表格 20260815_130511.html）：序号 -> (名称, 内容说明)
PDF_ITEM_TEXT = {
    1: ("1、证件齐全情况", ""),
    2: ("2、营业额、资金实力", "供应商最近三年的营业额情况，财务状况稳定。"),
    3: ("3、价格竞争力、支付方式", "行业内价格水平、支付方式符合公司要求情况。"),
    4: ("4、售后服务到位", "售后服务到位。"),
    5: ("5、质量管理体系健全", "质量管理体系健全。"),
    6: ("6、安全管理体系健全", "安全管理体系健全。"),
    7: ("7、厂区和办公区的整洁有序性", "厂区和办公区的整洁有序性。"),
    8: ("8、人员管理情况，配备足够的人员", "人员管理情况，配备足够的人员。"),
    9: ("9、业务管理流程清晰", "业务管理流程清晰。"),
    10: ("10、物料管理规范情况", "物料管理规范情况。"),
    11: ("11、设备配备情况", "设备配备情况。"),
    12: ("12、生产能力满足采购需求情况", "生产能力满足采购需求情况。"),
    13: ("13、生产的产品是否对生态环境造成污染，是否低碳、环保、节能、清洁，并通过相关审计或认证取得证书",
         "生产的产品是否对生态环境造成污染，是否低碳、环保、节能、清洁，并通过相关审计或认证取得证书。"),
}

# PDF 分类行展示文案（按参考表格 20260815_130511.html）：分类名 -> 展示文本
PDF_CATEGORY_TEXT = {"通用内容": "通用内容（必填）"}

FORM_TEXT = {"file_review": "文件审核", "site_visit": "现场考察"}
COMPANY_TYPES = ["国有独资", "外商独资", "民营", "个体工商户"]
GRADE_TEXT = {"A": "A类（80分以上）", "B": "B类（60-79分）", "C": "C类（60分以下）"}
CONCLUSION_TEXT = {
    "qualified": "合格，列入合格供应商或持续合作。",
    "reevaluate": "需进一步评估，暂不列入合格供应商。",
    "unqualified": "不合格，不列入合格供应商。",
}
TOTAL_MAX = sum(mx for _, _, _, _, mx in ITEM_TEMPLATE)


def _gen_no(db: Session) -> str:
    prefix = f"KA{datetime.now():%Y%m%d}"
    last = db.query(SupplierAssessment).filter(
        SupplierAssessment.assessment_no.like(f"{prefix}%")
    ).order_by(SupplierAssessment.assessment_no.desc()).first()
    seq = 1
    if last:
        try:
            seq = int(last.assessment_no[-3:]) + 1
        except ValueError:
            seq = 1
    return f"{prefix}{seq:03d}"


def _calc(score: float) -> tuple[str, str]:
    """按分数返回 (等级, 结论)"""
    if score >= 80:
        return "A", "qualified"
    if score >= 60:
        return "B", "reevaluate"
    return "C", "unqualified"


def _build_items(body: AssessmentCreate, assessment_id: int) -> list[AssessmentItem]:
    """按模板构建条目（只构建当前考核形式对应的评分组），用请求中的得分覆盖"""
    data = {it.item_no: it for it in body.items}
    group = _form_group(body.assess_form)
    rows = []
    for no, category, name, detail, max_score in ITEM_TEMPLATE:
        if no not in group:
            continue
        d = data.get(no)
        s = min(max((d.score if d else 0), 0), max_score) if max_score else (d.score if d else 0)
        rows.append(AssessmentItem(
            assessment_id=assessment_id,
            item_no=no,
            category=category,
            item_name=name,
            max_score=max_score,
            score=round(s, 1),
            remark=d.remark if d else "",
        ))
    return rows


def _assessment_out(a: SupplierAssessment, db: Session) -> dict:
    items = sorted(a.items, key=lambda x: x.item_no)
    files = db.query(AssessmentFile).filter(
        AssessmentFile.assessment_id == a.id
    ).order_by(AssessmentFile.cert_name).all()
    return {
        "id": a.id,
        "assessment_no": a.assessment_no,
        "supplier_id": a.supplier_id,
        "supplier_name": a.supplier.name if a.supplier else "",
        "assess_form": a.assess_form,
        "assess_date": a.assess_date,
        "contact_person": a.contact_person,
        "contact_phone": a.contact_phone,
        "fixed_phone": a.fixed_phone,
        "address": a.address,
        "company_type": a.company_type,
        "business_scope": a.business_scope,
        "total_score": a.total_score,
        "grade": a.grade,
        "conclusion": a.conclusion,
        "assessment_opinion": a.assessment_opinion,
        "evaluator": a.evaluator,
        "evaluator_date": a.evaluator_date,
        "approval_opinion": a.approval_opinion,
        "approver": a.approver,
        "approver_date": a.approver_date,
        "remark": a.remark,
        "created_at": a.created_at,
        "updated_at": a.updated_at,
        "items": [
            {
                "id": it.id,
                "item_no": it.item_no,
                "category": it.category,
                "item_name": it.item_name,
                "max_score": it.max_score,
                "score": it.score,
                "remark": it.remark,
            }
            for it in items
        ],
        "files": [
            {
                "id": f.id,
                "item_no": f.item_no,
                "cert_name": f.cert_name,
                "file_path": f.file_path,
                "file_name": f.file_name,
            }
            for f in files
        ],
    }


def db_query_files(assessment_id: int, _db=None):
    db = _db or SessionLocal()
    try:
        return db.query(AssessmentFile).filter(
            AssessmentFile.assessment_id == assessment_id
        ).all()
    finally:
        if not _db:
            db.close()


@router.get("", response_model=list[AssessmentOut], summary="考核记录列表")
def list_assessments(supplier_id: int = 0, grade: str = "", conclusion: str = "", keyword: str = "",
                     db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(SupplierAssessment)
    if supplier_id:
        q = q.filter(SupplierAssessment.supplier_id == supplier_id)
    if grade:
        q = q.filter(SupplierAssessment.grade == grade)
    if conclusion:
        q = q.filter(SupplierAssessment.conclusion == conclusion)
    if keyword:
        like = f"%{keyword}%"
        q = q.filter(or_(
            SupplierAssessment.assessment_no.like(like),
            SupplierAssessment.supplier.has(Supplier.name.like(like)),
        ))
    return [_assessment_out(a, db) for a in q.order_by(SupplierAssessment.id.desc()).all()]


@router.get("/qualified-suppliers", summary="合格供应商一览表")
def qualified_suppliers(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """结论为合格的考核记录（按厂家取最新一次）"""
    rows = db.query(SupplierAssessment).filter(
        SupplierAssessment.conclusion == "qualified"
    ).order_by(SupplierAssessment.id.desc()).all()
    seen: dict[int, SupplierAssessment] = {}
    for a in rows:
        if a.supplier_id not in seen:
            seen[a.supplier_id] = a
    return [_assessment_out(a, db) for a in seen.values()]


@router.post("", response_model=AssessmentOut, summary="新建考核记录")
def create_assessment(body: AssessmentCreate, db: Session = Depends(get_db),
                      user: User = Depends(get_current_user)):
    sup = db.get(Supplier, body.supplier_id)
    if not sup:
        raise HTTPException(status_code=404, detail="厂家不存在")

    group = _form_group(body.assess_form)
    scored = sum(it.score for it in body.items if it.item_no in group)
    total = round(scored, 1)
    grade, auto_conclusion = _calc(total)
    conclusion = body.conclusion or auto_conclusion

    # 基本信息默认带出厂家信息，未填则取厂家
    def pick(v, src):
        return v if v else src

    a = SupplierAssessment(
        assessment_no=_gen_no(db),
        supplier_id=body.supplier_id,
        assess_form=body.assess_form or "file_review",
        assess_date=body.assess_date,
        contact_person=pick(body.contact_person, sup.contact_person),
        contact_phone=pick(body.contact_phone, sup.contact_phone),
        fixed_phone=body.fixed_phone,
        address=pick(body.address, sup.address),
        company_type=body.company_type,
        business_scope=body.business_scope,
        total_score=total,
        grade=grade,
        conclusion=conclusion,
        assessment_opinion=body.assessment_opinion,
        evaluator=body.evaluator,
        evaluator_date=body.evaluator_date,
        approval_opinion=body.approval_opinion,
        approver=body.approver,
        approver_date=body.approver_date,
        remark=body.remark,
    )
    db.add(a)
    db.flush()
    for it in _build_items(body, a.id):
        db.add(it)
    db.commit()
    db.refresh(a)
    return _assessment_out(a, db)


@router.put("/{assessment_id}", response_model=AssessmentOut, summary="更新考核记录")
def update_assessment(assessment_id: int, body: AssessmentCreate,
                      db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = db.get(SupplierAssessment, assessment_id)
    if not a:
        raise HTTPException(status_code=404, detail="考核记录不存在")

    group = _form_group(body.assess_form)
    scored = sum(it.score for it in body.items if it.item_no in group)
    total = round(scored, 1)
    grade, auto_conclusion = _calc(total)
    conclusion = body.conclusion or auto_conclusion

    a.supplier_id = body.supplier_id
    a.assess_form = body.assess_form or "file_review"
    a.assess_date = body.assess_date
    a.contact_person = body.contact_person
    a.contact_phone = body.contact_phone
    a.fixed_phone = body.fixed_phone
    a.address = body.address
    a.company_type = body.company_type
    a.business_scope = body.business_scope
    a.total_score = total
    a.grade = grade
    a.conclusion = conclusion
    a.assessment_opinion = body.assessment_opinion
    a.evaluator = body.evaluator
    a.evaluator_date = body.evaluator_date
    a.approval_opinion = body.approval_opinion
    a.approver = body.approver
    a.approver_date = body.approver_date
    a.remark = body.remark

    # 重建条目（附件存于 assessment_files，不受条目重建影响）
    for it in list(a.items):
        db.delete(it)
    db.flush()
    for it in _build_items(body, a.id):
        db.add(it)
    db.commit()
    db.refresh(a)
    return _assessment_out(a, db)


@router.delete("/{assessment_id}", summary="删除考核记录")
def delete_assessment(assessment_id: int, db: Session = Depends(get_db),
                      user: User = Depends(get_current_user)):
    a = db.get(SupplierAssessment, assessment_id)
    if not a:
        raise HTTPException(status_code=404, detail="考核记录不存在")
    for f in db.query(AssessmentFile).filter(AssessmentFile.assessment_id == assessment_id).all():
        if f.file_path:
            p = os.path.join(settings.UPLOAD_DIR, f.file_path)
            if os.path.exists(p):
                os.remove(p)
    db.query(AssessmentFile).filter(AssessmentFile.assessment_id == assessment_id).delete()
    db.delete(a)
    db.commit()
    return {"ok": True}


# ---------- 考核资质 PDF 附件 ----------
def _item_file_dir():
    d = os.path.join(settings.UPLOAD_DIR, "assessment")
    os.makedirs(d, exist_ok=True)
    return d


@router.get("/{assessment_id}/files", summary="考核资质附件列表")
def list_assessment_files(assessment_id: int, db: Session = Depends(get_db),
                          user: User = Depends(get_current_user)):
    rows = db.query(AssessmentFile).filter(
        AssessmentFile.assessment_id == assessment_id
    ).order_by(AssessmentFile.cert_name).all()
    return [
        {"id": f.id, "item_no": f.item_no, "cert_name": f.cert_name,
         "file_name": f.file_name}
        for f in rows
    ]


@router.post("/{assessment_id}/files", summary="上传考核资质PDF")
async def upload_assessment_file(assessment_id: int, file: UploadFile, cert_name: str = Form(""),
                                 db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = db.get(SupplierAssessment, assessment_id)
    if not a:
        raise HTTPException(status_code=404, detail="考核记录不存在")
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="仅支持PDF文件")
    # 同证件替换旧文件；兼容旧数据：cert_name 为空的附件归入「其他」后重新上传，直接替换旧记录
    old = db.query(AssessmentFile).filter(
        AssessmentFile.assessment_id == assessment_id,
        AssessmentFile.cert_name == cert_name,
    ).first()
    if not old:
        old = db.query(AssessmentFile).filter(
            AssessmentFile.assessment_id == assessment_id,
            AssessmentFile.item_no == 1,
            AssessmentFile.cert_name == "",
        ).first()
        if old:
            old.cert_name = cert_name
    if old and old.file_path:
        p = os.path.join(settings.UPLOAD_DIR, old.file_path)
        if os.path.exists(p):
            os.remove(p)
        old.file_path = ""
        old.file_name = ""
    # 保存文件
    d = _item_file_dir()
    fname = f"assess_{assessment_id}_{cert_name.replace('/', '_')}.pdf"
    dest = os.path.join(d, fname)
    with open(dest, "wb") as fp:
        import shutil
        shutil.copyfileobj(file.file, fp)
    rel = os.path.join("assessment", fname).replace("\\", "/")
    if old:
        old.file_path = rel
        old.file_name = file.filename or "资质附件.pdf"
    else:
        db.add(AssessmentFile(
            assessment_id=assessment_id, item_no=1, cert_name=cert_name,
            file_path=rel, file_name=file.filename or "资质附件.pdf",
        ))
    db.commit()
    row = db.query(AssessmentFile).filter(
        AssessmentFile.assessment_id == assessment_id,
        AssessmentFile.cert_name == cert_name,
    ).first()
    return {"ok": True, "cert_name": cert_name, "file_name": file.filename,
            "file_id": row.id if row else 0}


@router.get("/files/{file_id}/file", summary="预览考核资质PDF")
def download_assessment_file(file_id: int, db: Session = Depends(get_db),
                             user: User = Depends(get_current_user)):
    f = db.get(AssessmentFile, file_id)
    if not f or not f.file_path:
        raise HTTPException(status_code=404, detail="附件不存在")
    p = os.path.join(settings.UPLOAD_DIR, f.file_path)
    if not os.path.exists(p):
        raise HTTPException(status_code=404, detail="附件文件已丢失")
    return FileResponse(p, media_type="application/pdf", filename=f.file_name or "资质附件.pdf")


@router.delete("/files/{file_id}", summary="删除考核资质PDF")
def delete_assessment_file(file_id: int, db: Session = Depends(get_db),
                           user: User = Depends(get_current_user)):
    f = db.get(AssessmentFile, file_id)
    if not f:
        raise HTTPException(status_code=404, detail="附件不存在")
    if f.file_path:
        p = os.path.join(settings.UPLOAD_DIR, f.file_path)
        if os.path.exists(p):
            os.remove(p)
    db.delete(f)
    db.commit()
    return {"ok": True}


# ---------- PDF 报告 ----------
def _pdf_fonts():
    """注册中文字体，返回 (正文字体, 标题字体)。

    优先使用项目内置字体 backend/fonts/（部署随项目走），
    找不到再按平台查找系统字体。
    """
    fonts_dir = os.path.join(BASE_DIR, "fonts")

    def _find(*paths):
        for p in paths:
            if os.path.exists(p):
                return p
        return None

    simsun = _find(
        os.path.join(fonts_dir, "simsun.ttc"),
        os.path.join(fonts_dir, "simsun.ttf"),
        "C:/Windows/Fonts/simsun.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    )
    simhei = _find(
        os.path.join(fonts_dir, "simhei.ttf"),
        "C:/Windows/Fonts/simhei.ttf",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    )

    if "SimSun" not in pdfmetrics.getRegisteredFontNames() and simsun:
        pdfmetrics.registerFont(TTFont("SimSun", simsun))
    if "SimHei" not in pdfmetrics.getRegisteredFontNames() and simhei:
        pdfmetrics.registerFont(TTFont("SimHei", simhei))

    if "SimSun" not in pdfmetrics.getRegisteredFontNames():
        raise HTTPException(status_code=500, detail="PDF 生成失败：未找到中文字体（simsun）")
    return "SimSun", "SimHei" if "SimHei" in pdfmetrics.getRegisteredFontNames() else "SimSun"


def _mk_para(text, style):
    return Paragraph(str(text or ""), style)


def _sheet_style(body_font, head_font):
    return TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), body_font),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ])


# ---------- 合格供应商一览表 PDF ----------
@router.get("/qualified-suppliers/pdf", summary="生成合格供应商一览表 PDF")
def qualified_pdf(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    body_font, head_font = _pdf_fonts()
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=15 * mm, bottomMargin=15 * mm,
                            leftMargin=18 * mm, rightMargin=18 * mm,
                            title="合格供应商一览表")

    style_title = ParagraphStyle("t", fontName=head_font, fontSize=16, alignment=TA_CENTER,
                                 leading=22, spaceAfter=6)
    style_para = ParagraphStyle("p", fontName=body_font, fontSize=9, leading=14, wordWrap="CJK")

    rows = db.query(SupplierAssessment).filter(
        SupplierAssessment.conclusion == "qualified"
    ).order_by(SupplierAssessment.supplier_id.asc(), SupplierAssessment.id.desc()).all()
    seen: dict[int, SupplierAssessment] = {}
    for a in rows:
        if a.supplier_id not in seen:
            seen[a.supplier_id] = a
    items = list(seen.values())

    story = []
    story.append(Paragraph("合格供应商一览表", style_title))
    story.append(Paragraph(
        f"生成日期：{datetime.now():%Y-%m-%d}　合格厂家数：{len(items)}", style_para))
    story.append(Spacer(1, 6))

    data = [[Paragraph(f"<b>{h}</b>", ParagraphStyle("h", fontName=head_font, fontSize=9,
                                                     alignment=TA_CENTER))
             for h in ("序号", "厂家名称", "考核编号", "考核形式", "总分", "等级")]]
    for i, a in enumerate(items, 1):
        data.append([
            Paragraph(str(i), style_para),
            Paragraph(a.supplier.name if a.supplier else "", style_para),
            Paragraph(a.assessment_no, style_para),
            Paragraph(FORM_TEXT.get(a.assess_form, a.assess_form), style_para),
            Paragraph(str(a.total_score), style_para),
            Paragraph(GRADE_TEXT.get(a.grade, a.grade), style_para),
        ])
    t = Table(data, colWidths=[14 * mm, 50 * mm, 42 * mm, 28 * mm, 20 * mm, 20 * mm])
    st = _sheet_style(body_font, head_font)
    st.add("ALIGN", (0, 1), (0, -1), "CENTER")
    st.add("ALIGN", (3, 1), (5, -1), "CENTER")
    t.setStyle(st)
    story.append(t)

    story.append(Spacer(1, 12))
    story.append(Paragraph(f"编制人：____________　　审核人：____________", style_para))

    doc.build(story)
    buf.seek(0)
    filename = f"合格供应商一览表_{datetime.now():%Y%m%d}.pdf"
    return StreamingResponse(
        buf,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=report.pdf; filename*=UTF-8''{quote(filename)}"},
    )


# ---------- PDF 报告 ----------
@router.get("/{assessment_id}/pdf", summary="生成考核评价 PDF 报告")
def assessment_pdf(assessment_id: int, db: Session = Depends(get_db),
                   user: User = Depends(get_current_user)):
    a = db.get(SupplierAssessment, assessment_id)
    if not a:
        raise HTTPException(status_code=404, detail="考核记录不存在")

    body_font, head_font = _pdf_fonts()
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=15 * mm, bottomMargin=15 * mm,
                            leftMargin=18 * mm, rightMargin=18 * mm,
                            title=f"{a.assessment_no} 供应商考核评价表")

    files = db.query(AssessmentFile).filter(
        AssessmentFile.assessment_id == assessment_id
    ).order_by(AssessmentFile.cert_name).all()

    style_title = ParagraphStyle("t", fontName=head_font, fontSize=16, alignment=TA_CENTER,
                                 leading=22, spaceAfter=6)
    style_sub = ParagraphStyle("s", fontName=head_font, fontSize=11, alignment=TA_CENTER,
                               leading=16, spaceAfter=8)
    style_para = ParagraphStyle("p", fontName=body_font, fontSize=9, leading=13, wordWrap="CJK")
    style_center = ParagraphStyle("c", fontName=body_font, fontSize=9, leading=13,
                                  alignment=TA_CENTER)
    style_label = ParagraphStyle("l", parent=style_para, fontName=head_font)
    style_ref = ParagraphStyle("r", parent=style_para, fontSize=9, leading=15)

    story = []
    story.append(Paragraph("供应商考核评价表", style_title))
    story.append(Spacer(1, 2))

    # 勾选的证件（兼容旧文案："（如果有）" -> "（如果有，请提供）"；「其他：补充说明」）
    checked_certs = set()
    other_text = ""
    for it in a.items:
        if it.item_no == 1 and it.remark:
            for x in it.remark.split("；"):
                x = x.strip()
                if not x:
                    continue
                if x.startswith("其他："):
                    other_text = x[3:].strip()
                    checked_certs.add("其他")
                elif x == "其他":
                    checked_certs.add("其他")
                else:
                    checked_certs.add(x.replace("（如果有）", "（如果有，请提供）"))
            break

    def box(checked):
        return "■" if checked else "□"

    def num_txt(v):
        return str(int(v)) if v == int(v) else str(v)

    # ---------- 基础信息表：供应商名称|值 联系人|值 地址|值 固定电话|值 公司性质|勾选 移动电话|值 经营范围|全行 考核形式|全行 ----------
    info = [
        [Paragraph("<b>供应商名称</b>", style_label), _mk_para(a.supplier.name if a.supplier else "", style_para),
         Paragraph("<b>联系人</b>", style_label), _mk_para(a.contact_person, style_para)],
        [Paragraph("<b>地址</b>", style_label), _mk_para(a.address, style_para),
         Paragraph("<b>固定电话</b>", style_label), _mk_para(a.fixed_phone, style_para)],
        [Paragraph("<b>公司性质</b>", style_label),
         Paragraph("　".join(f"{box(ct == a.company_type)} {ct}" for ct in COMPANY_TYPES), style_para),
         Paragraph("<b>移动电话</b>", style_label), _mk_para(a.contact_phone, style_para)],
        [Paragraph(f"<b>经营范围</b>：{a.business_scope}", style_para), "", "", ""],
        [Paragraph("<b>考核形式</b>：" + "　".join(f"{box(f == a.assess_form)} {t}" for f, t in FORM_TEXT.items()), style_para), "", "", ""],
    ]
    info_tbl = Table(info, colWidths=[24 * mm, 66 * mm, 24 * mm, 60 * mm])
    st = _sheet_style(body_font, head_font)
    st.add("SPAN", (0, 3), (-1, 3))
    st.add("SPAN", (0, 4), (-1, 4))
    info_tbl.setStyle(st)
    story.append(info_tbl)
    story.append(Spacer(1, 8))

    # ---------- 考核打分主表：考核内容 | 内容说明 | 分值 | 得分 ----------
    rows = [[Paragraph(f"<b>{h}</b>", ParagraphStyle("h", fontName=head_font, fontSize=9,
                                                     alignment=TA_CENTER))
             for h in ("考核内容", "内容说明", "分值", "得分")]]
    category_rows = {}  # 分类名 -> 主表行下标（分类行跨全列）
    category_seen = set()
    group = _form_group(a.assess_form)  # 只显示当前考核形式对应的评分组
    for it in sorted(a.items, key=lambda x: x.item_no):
        if it.item_no not in group:
            continue
        if it.category and it.category not in category_seen:
            category_seen.add(it.category)
            rows.append([Paragraph(f"<b>{PDF_CATEGORY_TEXT.get(it.category, it.category)}</b>",
                                   ParagraphStyle("c", fontName=head_font, fontSize=9, alignment=TA_CENTER)),
                         "", "", ""])
            category_rows[it.category] = len(rows) - 1
        name, detail = PDF_ITEM_TEXT.get(it.item_no, (it.item_name, it.remark or ""))
        if it.item_no == 1:
            # 12 项证件勾选（最后一项“其他”带横线或补充说明）；分值固定 50，得分取录入值（计入总分）
            detail = "<br/>".join(f"{box(c in checked_certs)} {c}" for c in CERT_LIST[:-1])
            detail += f"<br/>{box('其他' in checked_certs)} 其他：{other_text if other_text else '____________'}"
            max_txt, score_txt = "50", num_txt(it.score)
        else:
            max_txt = num_txt(it.max_score)
            score_txt = num_txt(it.score)
        rows.append([Paragraph(name, style_para), Paragraph(detail, style_para),
                     Paragraph(max_txt, style_center), Paragraph(score_txt, style_center)])

    # 总分
    rows.append([Paragraph("<b>总分</b>", style_label), Paragraph("", style_para),
                 Paragraph("<b>100</b>", style_center), Paragraph(f"<b>{num_txt(a.total_score)}</b>", style_center)])

    sheet = Table(rows, colWidths=[59 * mm, 87 * mm, 14 * mm, 14 * mm], repeatRows=1)
    st = _sheet_style(body_font, head_font)
    for pos in category_rows.values():
        st.add("SPAN", (0, pos), (-1, pos))
    sheet.setStyle(st)
    story.append(sheet)
    story.append(Spacer(1, 8))

    # ---------- 评分参考 ----------
    story.append(Paragraph(
        "<b>评分参考：</b>（1）80分以上为A类；（2）60-79分为B类；（3）60分以下为C类", style_ref))
    story.append(Spacer(1, 8))

    # ---------- 评价综合意见 / 审批意见 ----------
    conclusion_rows = {
        "qualified": "合格，列入合格供应商或持续合作。",
        "reevaluate": "需进一步评估，暂不列入合格供应商。",
        "unqualified": "不合格，不列入合格供应商。",
    }
    opinion = "<br/>".join(
        f"{box(c == a.conclusion)} {txt}" for c, txt in conclusion_rows.items()
    ) + f"<br/>评价人签字：{a.evaluator or ''}　　日期：{a.evaluator_date or ''}"
    approval = f"质量负责人签字：{a.approver or ''}　　日期：{a.approver_date or ''}"
    if a.approval_opinion:
        approval = f"{a.approval_opinion}<br/><br/>{approval}"
    opinion_tbl = Table([
        [Paragraph("<b>评价综合意见</b>", style_label), Paragraph(opinion, style_para)],
        [Paragraph("<b>审批意见</b>", style_label), Paragraph(approval, style_para)],
    ], colWidths=[28 * mm, 146 * mm])
    st = _sheet_style(body_font, head_font)
    opinion_tbl.setStyle(st)
    story.append(opinion_tbl)
    story.append(Spacer(1, 8))

    # ---------- 备注 ----------
    remark = f"{a.remark}<br/>" if a.remark else ""
    story.append(Paragraph(
        f"<b>备注：</b><br/>{remark}1.考核内容按考核形式选填。<br/>2.现场考察需三个评价人签字确认。", style_ref))

    doc.build(story)
    main_buf = BytesIO(buf.getvalue())

    # 拼接上传的资质 PDF 附件
    writer = PdfWriter()
    writer.append(main_buf)
    for f in files:
        p = os.path.join(settings.UPLOAD_DIR, f.file_path)
        if os.path.exists(p):
            try:
                writer.append(PdfReader(p))
            except Exception:
                pass
    out = BytesIO()
    writer.write(out)
    out.seek(0)

    filename = f"{a.assessment_no}_供应商考核评价表.pdf"
    return StreamingResponse(
        out,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=report.pdf; filename*=UTF-8''{quote(filename)}"},
    )
