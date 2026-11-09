# -*- coding: utf-8 -*-
"""临时排查：查看供应商编码字段与资质文件类型"""
import pymysql

c = pymysql.connect(
    host="localhost", port=3306, user="root", password="admin",
    database="reagent_db", charset="utf8mb4",
)
cur = c.cursor()
cur.execute("SELECT id, name, unified_code, license_number, production_license_number, filing_number, agreement_number FROM suppliers")
print("== 供应商 ==")
for row in cur.fetchall():
    print(" | ".join(str(x) if x else "-" for x in row))

cur.execute(
    "SELECT d.id, d.supplier_id, d.doc_type, d.doc_name, d.file_name "
    "FROM supplier_documents d ORDER BY d.supplier_id, d.id"
)
print("\n== 资质文件 ==")
for row in cur.fetchall():
    print(" | ".join(str(x) if x else "-" for x in row))
