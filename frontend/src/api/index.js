import request from '../utils/request'

// 认证
export const login = (data) => request.post('/auth/login', data)
export const getMe = () => request.get('/auth/me')

// 用户管理
export const listUsers = () => request.get('/users')
export const createUser = (data) => request.post('/users', data)
export const updateUser = (id, data) => request.put(`/users/${id}`, data)
export const deleteUser = (id) => request.delete(`/users/${id}`)

// 厂家
export const listSuppliers = (params) => request.get('/suppliers', { params })
export const getSupplier = (id) => request.get(`/suppliers/${id}`)
export const createSupplier = (data) => request.post('/suppliers', data)
export const updateSupplier = (id, data) => request.put(`/suppliers/${id}`, data)
export const deleteSupplier = (id) => request.delete(`/suppliers/${id}`)
export const listDocuments = (id) => request.get(`/suppliers/${id}/documents`)
export const uploadDocument = (id, formData) =>
  request.post(`/suppliers/${id}/documents`, formData, { headers: { 'Content-Type': 'multipart/form-data' } })
export const deleteDocument = (docId) => request.delete(`/suppliers/documents/${docId}`)
export const renameSupplierDocument = (docId, data) => request.put(`/suppliers/documents/${docId}`, data)
export const documentUrl = (docId) => `/api/suppliers/documents/${docId}/file`
export const exportMaterials = (id) => `/api/suppliers/${id}/materials/export`

// 库区
export const listStorageAreas = () => request.get('/storage-areas')
export const createStorageArea = (data) => request.post('/storage-areas', data)
export const updateStorageArea = (id, data) => request.put(`/storage-areas/${id}`, data)
export const deleteStorageArea = (id) => request.delete(`/storage-areas/${id}`)

// 试剂分类
export const listReagentCategories = () => request.get('/reagent-categories')
export const createReagentCategory = (data) => request.post('/reagent-categories', data)
export const updateReagentCategory = (id, data) => request.put(`/reagent-categories/${id}`, data)
export const deleteReagentCategory = (id) => request.delete(`/reagent-categories/${id}`)

// 试剂
export const listReagents = (params) => request.get('/reagents', { params })
export const nextReagentCode = () => request.get('/reagents/next-code')
export const reagentByBarcode = (barcode) => request.get(`/reagents/by-barcode/${encodeURIComponent(barcode)}`)
export const listAllReagentDocuments = () => request.get('/reagents/documents')
export const listReagentDocuments = (id) => request.get(`/reagents/${id}/documents`)
export const uploadReagentDocument = (id, formData) =>
  request.post(`/reagents/${id}/documents`, formData, { headers: { 'Content-Type': 'multipart/form-data' } })
export const deleteReagentDocument = (docId) => request.delete(`/reagents/documents/${docId}`)
export const reagentDocumentUrl = (docId) => `/api/reagents/documents/${docId}/file`
export const reagentOptions = (params) => request.get('/reagents/options', { params })
export const getReagent = (id) => request.get(`/reagents/${id}`)
export const createReagent = (data) => request.post('/reagents', data)
export const updateReagent = (id, data) => request.put(`/reagents/${id}`, data)
export const deleteReagent = (id) => request.delete(`/reagents/${id}`)

// 采购订单
export const listPurchaseOrders = (params) => request.get('/purchase-orders', { params })
export const getPurchaseOrder = (id) => request.get(`/purchase-orders/${id}`)
export const createPurchaseOrder = (data) => request.post('/purchase-orders', data)
export const deletePurchaseOrder = (id) => request.delete(`/purchase-orders/${id}`)

// 账单管理
export const listBills = (params) => request.get('/bills', { params })
export const billAvailableOrders = (supplierId) => request.get('/bills/available-orders', { params: { supplier_id: supplierId } })
export const createBill = (data) => request.post('/bills', data)
export const settleBill = (id, data) => request.post(`/bills/${id}/settle`, data)
export const deleteBill = (id) => request.delete(`/bills/${id}`)

// 供应商考察评价
export const listAssessments = (params) => request.get('/assessments', { params })
export const createAssessment = (data) => request.post('/assessments', data)
export const updateAssessment = (id, data) => request.put(`/assessments/${id}`, data)
export const deleteAssessment = (id) => request.delete(`/assessments/${id}`)
export const assessmentPdfUrl = (id) => `/api/assessments/${id}/pdf`
export const qualifiedSuppliers = () => request.get('/assessments/qualified-suppliers')
export const qualifiedPdfUrl = () => '/api/assessments/qualified-suppliers/pdf'
export const listAssessmentFiles = (id) => request.get(`/assessments/${id}/files`)
export const uploadAssessmentFile = (id, formData) =>
  request.post(`/assessments/${id}/files`, formData, { headers: { 'Content-Type': 'multipart/form-data' } })
export const assessmentFileUrl = (fileId) => `/api/assessments/files/${fileId}/file`
export const deleteAssessmentFile = (fileId) => request.delete(`/assessments/files/${fileId}`)

// 出入库 / 库存
export const stockIn = (data) => request.post('/inventory/in', data)
export const stockOut = (data) => request.post('/inventory/out', data)
export const createStockInOrder = (data) => request.post('/inventory/orders/in', data)
export const createStockOutOrder = (data) => request.post('/inventory/orders/out', data)
export const createStockReturnOrder = (data) => request.post('/inventory/orders/return', data)
export const listOrders = (params) => request.get('/inventory/orders', { params })
export const exportOrders = (params) => request.get('/inventory/orders/export', { params, responseType: 'blob' })
export const listMovements = (params) => request.get('/inventory/movements', { params })
export const listStock = () => request.get('/inventory/stock')
export const getReagentBatches = (reagentId) => request.get('/inventory/batches', { params: { reagent_id: reagentId } })
export const inventoryOverview = () => request.get('/inventory/overview')
export const expiryAlert = () => request.get('/inventory/expiry-alert')

// 统计
export const movementTrend = (months) => request.get('/stats/movement-trend', { params: { months } })
export const categoryDist = () => request.get('/stats/category-dist')
export const areaDist = () => request.get('/stats/area-dist')
export const manufacturerDist = () => request.get('/stats/manufacturer-dist')
export const stockAlert = () => request.get('/stats/stock-alert')
