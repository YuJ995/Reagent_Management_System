-- ============================================================
-- 试剂管理系统 数据库导入脚本
-- 生成时间: 2026-08-15
-- 包含: 建库 + 建表 + 演示数据（采购订单 / 账单 / 供应商考察评价 / 用户权限）
-- 导入方式: mysql -u root -p < reagent_db.sql
-- ============================================================
SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS=0;
DROP DATABASE IF EXISTS reagent_db;
CREATE DATABASE reagent_db DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
USE reagent_db;

DROP TABLE IF EXISTS `users`;
CREATE TABLE `users` (
  `id` int NOT NULL AUTO_INCREMENT,
  `username` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `password_hash` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `real_name` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `role` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `permissions` text COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '可负责模块权限(JSON数组)，admin忽略',
  `created_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `ix_users_username` (`username`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `suppliers`;
CREATE TABLE `suppliers` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '厂家名称',
  `unified_code` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '统一社会信用代码',
  `license_number` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '医疗器械经营许可证编号',
  `contact_person` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '联系人',
  `contact_phone` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '联系电话',
  `address` varchar(300) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '地址',
  `email` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '邮箱',
  `qualification` text COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '资质情况说明',
  `remark` text COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '备注',
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  `production_license_number` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '生产许可证编号',
  `filing_number` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '备案凭证编号',
  `agreement_number` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '质量保证协议编号',
  PRIMARY KEY (`id`),
  KEY `ix_suppliers_name` (`name`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `supplier_documents`;
CREATE TABLE `supplier_documents` (
  `id` int NOT NULL AUTO_INCREMENT,
  `supplier_id` int NOT NULL,
  `doc_type` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '文件类型',
  `doc_name` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '文件名称',
  `file_name` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '原始文件名',
  `file_path` varchar(300) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '存储相对路径',
  `file_size` int NOT NULL COMMENT '文件大小(字节)',
  `uploaded_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `ix_supplier_documents_supplier_id` (`supplier_id`),
  CONSTRAINT `supplier_documents_ibfk_1` FOREIGN KEY (`supplier_id`) REFERENCES `suppliers` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=8 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `storage_areas`;
CREATE TABLE `storage_areas` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '库区名称',
  `code` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '库区编号',
  `temp_range` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '温度要求',
  `humidity_range` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '湿度要求',
  `remark` varchar(300) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '备注',
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `reagent_categories`;
CREATE TABLE `reagent_categories` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '分类名称',
  `sort_order` int NOT NULL COMMENT '排序号',
  `remark` varchar(300) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '备注',
  `created_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `reagents`;
CREATE TABLE `reagents` (
  `id` int NOT NULL AUTO_INCREMENT,
  `code` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `barcode` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `name` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '试剂名称',
  `spec` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '规格型号',
  `cas_no` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT 'CAS号',
  `unit` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '计量单位',
  `category` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '试剂分类',
  `manufacturer_id` int NOT NULL COMMENT '生产厂家',
  `storage_env` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '存放环境要求',
  `area_id` int NOT NULL COMMENT '存放库区',
  `is_medical` tinyint(1) NOT NULL COMMENT '是否医疗器械',
  `min_stock` int NOT NULL COMMENT '库存预警下限',
  `remark` text COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '备注',
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  `shelf_life` int DEFAULT '0' COMMENT '保质期数值',
  `shelf_life_unit` varchar(10) COLLATE utf8mb4_unicode_ci DEFAULT '天' COMMENT '保质期单位(天/月/年)',
  `expiry_alert_days` int NOT NULL DEFAULT '0' COMMENT '有效期预警天数(0=不预警)',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_reagent_code` (`code`),
  UNIQUE KEY `uq_reagent_barcode` (`barcode`),
  KEY `ix_reagents_area_id` (`area_id`),
  KEY `ix_reagents_name` (`name`),
  KEY `ix_reagents_manufacturer_id` (`manufacturer_id`),
  CONSTRAINT `reagents_ibfk_1` FOREIGN KEY (`manufacturer_id`) REFERENCES `suppliers` (`id`),
  CONSTRAINT `reagents_ibfk_2` FOREIGN KEY (`area_id`) REFERENCES `storage_areas` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `reagent_documents`;
CREATE TABLE `reagent_documents` (
  `id` int NOT NULL AUTO_INCREMENT,
  `reagent_id` int NOT NULL,
  `doc_type` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '文件类型',
  `doc_name` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '文件名称',
  `file_name` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '原始文件名',
  `file_path` varchar(300) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '存储相对路径',
  `file_size` int NOT NULL COMMENT '文件大小(字节)',
  `uploaded_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `ix_reagent_documents_reagent_id` (`reagent_id`),
  CONSTRAINT `reagent_documents_ibfk_1` FOREIGN KEY (`reagent_id`) REFERENCES `reagents` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=14 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 采购订单（入库时关联，账单按订单结算，一张订单一张账单）
-- ============================================================
DROP TABLE IF EXISTS `purchase_orders`;
CREATE TABLE `purchase_orders` (
  `id` int NOT NULL AUTO_INCREMENT,
  `order_no` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '订单号',
  `supplier_id` int NOT NULL COMMENT '厂家',
  `order_date` varchar(10) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '订单日期(YYYY-MM-DD)',
  `status` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT 'open' COMMENT 'open-待入库/partial-部分入库/done-已入库完成',
  `total_amount` float DEFAULT '0' COMMENT '订单总金额',
  `remark` text COLLATE utf8mb4_unicode_ci COMMENT '备注',
  `created_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `ix_purchase_orders_order_no` (`order_no`),
  KEY `ix_purchase_orders_supplier_id` (`supplier_id`),
  CONSTRAINT `purchase_orders_ibfk_1` FOREIGN KEY (`supplier_id`) REFERENCES `suppliers` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `purchase_order_items`;
CREATE TABLE `purchase_order_items` (
  `id` int NOT NULL AUTO_INCREMENT,
  `order_id` int NOT NULL COMMENT '订单',
  `reagent_id` int NOT NULL COMMENT '试剂',
  `quantity` float NOT NULL COMMENT '采购数量',
  `unit_price` float DEFAULT '0' COMMENT '单价',
  `amount` float DEFAULT '0' COMMENT '金额',
  `received_quantity` float DEFAULT '0' COMMENT '已入库数量',
  `remark` varchar(200) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '备注',
  PRIMARY KEY (`id`),
  KEY `ix_purchase_order_items_order_id` (`order_id`),
  KEY `ix_purchase_order_items_reagent_id` (`reagent_id`),
  CONSTRAINT `purchase_order_items_ibfk_1` FOREIGN KEY (`order_id`) REFERENCES `purchase_orders` (`id`),
  CONSTRAINT `purchase_order_items_ibfk_2` FOREIGN KEY (`reagent_id`) REFERENCES `reagents` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 采购账单（按采购订单生成；bill_orders 关联入库批次行）
-- ============================================================
DROP TABLE IF EXISTS `bills`;
CREATE TABLE `bills` (
  `id` int NOT NULL AUTO_INCREMENT,
  `bill_no` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '账单号',
  `supplier_id` int NOT NULL COMMENT '厂家',
  `purchase_order_id` int DEFAULT NULL COMMENT '采购订单',
  `total_amount` float DEFAULT '0' COMMENT '账单总金额',
  `settled_amount` float DEFAULT '0' COMMENT '已结算金额',
  `status` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT 'unsettled' COMMENT 'unsettled-未结/partial-部分结算/settled-已结',
  `settle_time` datetime DEFAULT NULL COMMENT '结清时间',
  `remark` text COLLATE utf8mb4_unicode_ci COMMENT '备注',
  `created_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `ix_bills_bill_no` (`bill_no`),
  KEY `ix_bills_supplier_id` (`supplier_id`),
  KEY `ix_bills_purchase_order_id` (`purchase_order_id`),
  CONSTRAINT `bills_ibfk_1` FOREIGN KEY (`supplier_id`) REFERENCES `suppliers` (`id`),
  CONSTRAINT `bills_ibfk_2` FOREIGN KEY (`purchase_order_id`) REFERENCES `purchase_orders` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `bill_orders`;
CREATE TABLE `bill_orders` (
  `id` int NOT NULL AUTO_INCREMENT,
  `bill_id` int NOT NULL,
  `item_id` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `ix_bill_orders_bill_id` (`bill_id`),
  KEY `ix_bill_orders_item_id` (`item_id`),
  CONSTRAINT `bill_orders_ibfk_1` FOREIGN KEY (`bill_id`) REFERENCES `bills` (`id`) ON DELETE CASCADE,
  CONSTRAINT `bill_orders_ibfk_2` FOREIGN KEY (`item_id`) REFERENCES `inventory_order_items` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 供应商考察评价（文件审核/现场考察 二选一，满分恒为 100）
-- ============================================================
DROP TABLE IF EXISTS `supplier_assessments`;
CREATE TABLE `supplier_assessments` (
  `id` int NOT NULL AUTO_INCREMENT,
  `assessment_no` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '考核编号',
  `supplier_id` int NOT NULL COMMENT '被考核厂家',
  `assess_form` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT 'file_review' COMMENT '考核形式：file_review-文件审核/site_visit-现场考察',
  `assess_date` varchar(10) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '考核日期(YYYY-MM-DD)',
  `contact_person` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '联系人',
  `contact_phone` varchar(30) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '移动电话',
  `fixed_phone` varchar(30) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '固定电话',
  `address` varchar(300) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '地址',
  `company_type` varchar(30) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '公司性质',
  `business_scope` varchar(300) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '经营范围',
  `total_score` float DEFAULT '0' COMMENT '总分',
  `grade` varchar(2) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '等级：A/B/C',
  `conclusion` varchar(30) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '结论：qualified-合格/reevaluate-需评估/unqualified-不合格',
  `assessment_opinion` text COLLATE utf8mb4_unicode_ci COMMENT '评价综合意见',
  `evaluator` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '评价人签字',
  `evaluator_date` varchar(10) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '评价日期(YYYY-MM-DD)',
  `approval_opinion` text COLLATE utf8mb4_unicode_ci COMMENT '审批意见',
  `approver` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '质量负责人签字',
  `approver_date` varchar(10) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '审批日期(YYYY-MM-DD)',
  `remark` text COLLATE utf8mb4_unicode_ci COMMENT '备注',
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `ix_supplier_assessments_assessment_no` (`assessment_no`),
  KEY `ix_supplier_assessments_supplier_id` (`supplier_id`),
  CONSTRAINT `supplier_assessments_ibfk_1` FOREIGN KEY (`supplier_id`) REFERENCES `suppliers` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `assessment_items`;
CREATE TABLE `assessment_items` (
  `id` int NOT NULL AUTO_INCREMENT,
  `assessment_id` int NOT NULL COMMENT '考核记录',
  `item_no` int DEFAULT '0' COMMENT '序号',
  `category` varchar(30) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '分类：通用内容/文件审核内容/现场考察内容',
  `item_name` varchar(200) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '条目名称',
  `max_score` float DEFAULT '0' COMMENT '满分',
  `score` float DEFAULT '0' COMMENT '得分',
  `remark` varchar(300) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '备注/勾选证件等',
  PRIMARY KEY (`id`),
  KEY `ix_assessment_items_assessment_id` (`assessment_id`),
  CONSTRAINT `assessment_items_ibfk_1` FOREIGN KEY (`assessment_id`) REFERENCES `supplier_assessments` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `assessment_files`;
CREATE TABLE `assessment_files` (
  `id` int NOT NULL AUTO_INCREMENT,
  `assessment_id` int NOT NULL COMMENT '考核记录',
  `item_no` int DEFAULT '0' COMMENT '所属条目序号（证件齐全情况为1）',
  `cert_name` varchar(200) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '证件名称',
  `file_path` varchar(300) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT 'PDF附件路径',
  `file_name` varchar(200) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '原始文件名',
  `created_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `ix_assessment_files_assessment_id` (`assessment_id`),
  CONSTRAINT `assessment_files_ibfk_1` FOREIGN KEY (`assessment_id`) REFERENCES `supplier_assessments` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=1 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `inventory_orders`;
CREATE TABLE `inventory_orders` (
  `id` int NOT NULL AUTO_INCREMENT,
  `order_no` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '单号',
  `move_type` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT 'in-入库单 / out-出库单',
  `supplier_id` int DEFAULT NULL COMMENT '入库来源厂家',
  `purchase_order_id` int DEFAULT NULL COMMENT '关联采购订单',
  `use_dept` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '出库去向科室/用途',
  `total_quantity` float NOT NULL COMMENT '总数量',
  `total_amount` float NOT NULL COMMENT '总金额',
  `operator_id` int NOT NULL COMMENT '操作人',
  `remark` text COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '备注',
  `created_at` datetime NOT NULL,
  `receiver` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '' COMMENT '出库领用人',
  `return_date` varchar(10) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '回退日期',
  `return_dest` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '回退去向',
  PRIMARY KEY (`id`),
  UNIQUE KEY `ix_inventory_orders_order_no` (`order_no`),
  KEY `supplier_id` (`supplier_id`),
  KEY `operator_id` (`operator_id`),
  KEY `ix_inventory_orders_purchase_order_id` (`purchase_order_id`),
  KEY `ix_inventory_orders_created_at` (`created_at`),
  CONSTRAINT `inventory_orders_ibfk_1` FOREIGN KEY (`supplier_id`) REFERENCES `suppliers` (`id`),
  CONSTRAINT `inventory_orders_ibfk_2` FOREIGN KEY (`operator_id`) REFERENCES `users` (`id`),
  CONSTRAINT `inventory_orders_ibfk_3` FOREIGN KEY (`purchase_order_id`) REFERENCES `purchase_orders` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `inventory_order_items`;
CREATE TABLE `inventory_order_items` (
  `id` int NOT NULL AUTO_INCREMENT,
  `order_id` int NOT NULL COMMENT '单据',
  `reagent_id` int NOT NULL COMMENT '试剂',
  `supplier_id` int DEFAULT NULL COMMENT '明细行来源厂家',
  `batch_no` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '批号',
  `production_date` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '生产日期',
  `expiry_date` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '有效期至',
  `quantity` float NOT NULL COMMENT '数量',
  `unit_price` float NOT NULL COMMENT '单价',
  `amount` float NOT NULL COMMENT '金额',
  `remark` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '备注',
  PRIMARY KEY (`id`),
  KEY `ix_inventory_order_items_reagent_id` (`reagent_id`),
  KEY `ix_inventory_order_items_order_id` (`order_id`),
  CONSTRAINT `inventory_order_items_ibfk_1` FOREIGN KEY (`order_id`) REFERENCES `inventory_orders` (`id`),
  CONSTRAINT `inventory_order_items_ibfk_2` FOREIGN KEY (`reagent_id`) REFERENCES `reagents` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=22 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `inventory_movements`;
CREATE TABLE `inventory_movements` (
  `id` int NOT NULL AUTO_INCREMENT,
  `reagent_id` int NOT NULL COMMENT '试剂',
  `move_type` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT 'in-入库 / out-出库',
  `quantity` float NOT NULL COMMENT '数量',
  `unit_price` float NOT NULL COMMENT '单价',
  `supplier_id` int DEFAULT NULL COMMENT '入库来源厂家',
  `use_dept` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '出库去向科室/用途',
  `operator_id` int NOT NULL COMMENT '操作人',
  `move_time` datetime NOT NULL,
  `remark` text COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '备注',
  `batch_no` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '批号',
  `production_date` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '生产日期(YYYY-MM-DD)',
  `expiry_date` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '有效期至(YYYY-MM-DD)',
  PRIMARY KEY (`id`),
  KEY `supplier_id` (`supplier_id`),
  KEY `operator_id` (`operator_id`),
  KEY `ix_inventory_movements_reagent_id` (`reagent_id`),
  KEY `ix_inventory_movements_move_time` (`move_time`),
  CONSTRAINT `inventory_movements_ibfk_1` FOREIGN KEY (`reagent_id`) REFERENCES `reagents` (`id`),
  CONSTRAINT `inventory_movements_ibfk_2` FOREIGN KEY (`supplier_id`) REFERENCES `suppliers` (`id`),
  CONSTRAINT `inventory_movements_ibfk_3` FOREIGN KEY (`operator_id`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=22 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `stock`;
CREATE TABLE `stock` (
  `id` int NOT NULL AUTO_INCREMENT,
  `reagent_id` int NOT NULL COMMENT '试剂',
  `quantity` float NOT NULL COMMENT '当前库存数量',
  `updated_at` datetime NOT NULL DEFAULT (now()),
  `batch_no` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '批号',
  `production_date` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '生产日期',
  `expiry_date` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT '' COMMENT '有效期至',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_reagent_batch` (`reagent_id`,`batch_no`),
  CONSTRAINT `stock_ibfk_1` FOREIGN KEY (`reagent_id`) REFERENCES `reagents` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=14 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

SET FOREIGN_KEY_CHECKS=1;
-- 导入完成
