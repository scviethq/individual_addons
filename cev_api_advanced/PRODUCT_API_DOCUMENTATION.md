# Product API Documentation - Pydantic Service

Tài liệu đầy đủ về Product API sử dụng Pydantic v2.

## Base URL

```
http://your-odoo-server.com/api/v2/product_pydantic/
```

## Authentication

Tất cả endpoints yêu cầu authentication:

```
Authorization: Bearer <jwt_token>
```

Hoặc:

```
X-API-Key: <api_key>
```

---

## Endpoints

### 1. CREATE - Tạo mới Product

**POST** `/api/v2/product_pydantic/` hoặc `/api/v2/product_pydantic/create`

**Request Body:**
```json
{
  "name": "Product Name",
  "default_code": "PROD-001",
  "barcode": "1234567890123",
  "type": "product",
  "categ_id": 1,
  "list_price": 100.0,
  "standard_price": 50.0,
  "uom_id": 1,
  "uom_po_id": 1,
  "description": "Product description",
  "description_sale": "Sale description",
  "description_purchase": "Purchase description",
  "sale_ok": true,
  "purchase_ok": true,
  "active": true,
  "weight": 1.5,
  "volume": 0.1
}
```

**Response:** `200 OK`
```json
{
  "id": 1,
  "name": "Product Name",
  "default_code": "PROD-001",
  "barcode": "1234567890123",
  "type": "product",
  "categ_id": 1,
  "category": {
    "id": 1,
    "name": "All / Saleable"
  },
  "list_price": 100.0,
  "standard_price": 50.0,
  "uom_id": 1,
  "uom": {
    "id": 1,
    "name": "Units"
  },
  "uom_po_id": 1,
  "uom_po": {
    "id": 1,
    "name": "Units"
  },
  "description": "Product description",
  "description_sale": "Sale description",
  "description_purchase": "Purchase description",
  "sale_ok": true,
  "purchase_ok": true,
  "active": true,
  "weight": 1.5,
  "volume": 0.1,
  "qty_available": 0.0,
  "create_date": "2024-01-01T00:00:00",
  "write_date": "2024-01-01T00:00:00"
}
```

**Example:**
```bash
curl -X POST "http://your-odoo-server.com/api/v2/product_pydantic/create" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Product Name",
    "default_code": "PROD-001",
    "type": "product",
    "list_price": 100.0,
    "standard_price": 50.0,
    "sale_ok": true,
    "purchase_ok": true
  }'
```

---

### 2. READ - Lấy thông tin Product

**GET** `/api/v2/product_pydantic/<id>` hoặc `/api/v2/product_pydantic/<id>/get`

**Response:** `200 OK`
```json
{
  "id": 1,
  "name": "Product Name",
  "default_code": "PROD-001",
  "barcode": "1234567890123",
  "type": "product",
  "category": {
    "id": 1,
    "name": "All / Saleable"
  },
  "list_price": 100.0,
  "standard_price": 50.0,
  "uom": {
    "id": 1,
    "name": "Units"
  },
  "sale_ok": true,
  "purchase_ok": true,
  "active": true,
  "qty_available": 10.0,
  "create_date": "2024-01-01T00:00:00",
  "write_date": "2024-01-01T00:00:00"
}
```

**Example:**
```bash
curl -X GET "http://your-odoo-server.com/api/v2/product_pydantic/1" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

**Error:** `404 Not Found` nếu product không tồn tại

---

### 3. SEARCH - Tìm kiếm Products

**GET** `/api/v2/product_pydantic/search`

**Query Parameters:**
- `name` (optional): Tìm theo tên (partial match, case-insensitive)
- `default_code` (optional): Tìm theo default_code (exact match)
- `barcode` (optional): Tìm theo barcode (exact match)
- `type` (optional): Filter theo type: `consu`, `service`, `product`
- `categ_id` (optional): Filter theo category ID
- `sale_ok` (optional): Filter theo sale_ok (true/false)
- `purchase_ok` (optional): Filter theo purchase_ok (true/false)
- `active` (optional): Filter theo active (true/false)
- `limit` (optional, default: 20): Số lượng kết quả tối đa (1-100)
- `offset` (optional, default: 0): Số lượng records bỏ qua

**Response:** `200 OK`
```json
{
  "count": 50,
  "limit": 20,
  "offset": 0,
  "rows": [
    {
      "id": 1,
      "name": "Product 1",
      "default_code": "PROD-001",
      "barcode": "1234567890123",
      "type": "product",
      "list_price": 100.0,
      "active": true
    },
    {
      "id": 2,
      "name": "Product 2",
      "default_code": "PROD-002",
      "barcode": null,
      "type": "service",
      "list_price": 50.0,
      "active": true
    }
  ]
}
```

**Example:**
```bash
# Search by name
curl -X GET "http://your-odoo-server.com/api/v2/product_pydantic/search?name=Product&limit=10" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"

# Search by default_code
curl -X GET "http://your-odoo-server.com/api/v2/product_pydantic/search?default_code=PROD-001" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"

# Search with multiple filters
curl -X GET "http://your-odoo-server.com/api/v2/product_pydantic/search?type=product&sale_ok=true&active=true&limit=50" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

---

### 4. UPDATE - Cập nhật Product

**PUT** `/api/v2/product_pydantic/<id>/update`

**Request Body:** (Tất cả fields đều optional)
```json
{
  "name": "Updated Product Name",
  "list_price": 120.0,
  "standard_price": 60.0,
  "active": false
}
```

**Response:** `200 OK`
```json
{
  "id": 1,
  "name": "Updated Product Name",
  "default_code": "PROD-001",
  "type": "product",
  "list_price": 120.0,
  "standard_price": 60.0,
  "sale_ok": true,
  "purchase_ok": true,
  "active": false,
  ...
}
```

**Example:**
```bash
curl -X PUT "http://your-odoo-server.com/api/v2/product_pydantic/1/update" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "list_price": 120.0,
    "standard_price": 60.0
  }'
```

**Error:** 
- `404 Not Found` nếu product không tồn tại
- `400 Bad Request` nếu validation failed

---

### 5. DELETE - Xóa Product

**DELETE** `/api/v2/product_pydantic/<id>/delete`

**Response:** `200 OK`
```json
{
  "success": true,
  "message": "Product with ID 1 deleted successfully",
  "deleted_id": 1
}
```

**Example:**
```bash
curl -X DELETE "http://your-odoo-server.com/api/v2/product_pydantic/1/delete" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

**Error:**
- `404 Not Found` nếu product không tồn tại
- `403 Forbidden` nếu không có quyền xóa

---

### 6. BATCH CREATE - Tạo nhiều Products

**POST** `/api/v2/product_pydantic/batch/create`

**Request Body:**
```json
[
  {
    "name": "Product 1",
    "default_code": "PROD-001",
    "type": "product",
    "list_price": 100.0
  },
  {
    "name": "Product 2",
    "default_code": "PROD-002",
    "type": "service",
    "list_price": 50.0
  }
]
```

**Response:** `200 OK`
```json
[
  {
    "id": 1,
    "name": "Product 1",
    "default_code": "PROD-001",
    "type": "product",
    "list_price": 100.0,
    ...
  },
  {
    "id": 2,
    "name": "Product 2",
    "default_code": "PROD-002",
    "type": "service",
    "list_price": 50.0,
    ...
  }
]
```

**Example:**
```bash
curl -X POST "http://your-odoo-server.com/api/v2/product_pydantic/batch/create" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '[
    {
      "name": "Product 1",
      "default_code": "PROD-001",
      "type": "product",
      "list_price": 100.0
    },
    {
      "name": "Product 2",
      "default_code": "PROD-002",
      "type": "service",
      "list_price": 50.0
    }
  ]'
```

**Limits:**
- Minimum: 1 product
- Maximum: 100 products per request

---

## Validation Rules

### ProductCreate
- `name`: Required, 1-255 characters
- `default_code`: Optional, max 255 characters
- `barcode`: Optional, max 255 characters
- `type`: Required, must be one of: `consu`, `service`, `product` (default: `consu`)
- `categ_id`: Optional, must exist in database
- `list_price`: Optional, >= 0
- `standard_price`: Optional, >= 0
- `uom_id`: Optional, must exist in database
- `uom_po_id`: Optional, must exist in database
- `description`: Optional
- `description_sale`: Optional
- `description_purchase`: Optional
- `sale_ok`: Optional, default: true
- `purchase_ok`: Optional, default: true
- `active`: Optional, default: true
- `weight`: Optional, >= 0
- `volume`: Optional, >= 0

### ProductUpdate
- Tất cả fields đều optional
- Validation rules giống ProductCreate

### ProductSearchParam
- `name`: Optional, max 255 characters
- `default_code`: Optional, max 255 characters (exact match)
- `barcode`: Optional, max 255 characters (exact match)
- `type`: Optional, must be one of: `consu`, `service`, `product`
- `categ_id`: Optional
- `sale_ok`: Optional (true/false)
- `purchase_ok`: Optional (true/false)
- `active`: Optional (true/false)
- `limit`: Optional, 1-100, default: 20
- `offset`: Optional, >= 0, default: 0

---

## Product Types

- **`consu`**: Consumable - Sản phẩm tiêu dùng (không quản lý tồn kho)
- **`service`**: Service - Dịch vụ
- **`product`**: Storable Product - Sản phẩm có quản lý tồn kho

---

## Error Responses

### 400 Bad Request
```json
{
  "error": "Validation error",
  "message": "Product type must be one of: consu, service, product"
}
```

### 401 Unauthorized
```json
{
  "error": "Unauthorized",
  "message": "Invalid or missing authentication token"
}
```

### 403 Forbidden
```json
{
  "error": "Forbidden",
  "message": "You don't have permission to perform this action"
}
```

### 404 Not Found
```json
{
  "error": "Not Found",
  "message": "Product with ID 999 not found"
}
```

### 429 Too Many Requests
```json
{
  "error": "Rate limit exceeded",
  "message": "Rate limit exceeded: 101 requests in the last minute"
}
```

---

## Rate Limits

- **CREATE**: 50 requests/minute
- **GET**: No limit (but subject to general rate limit)
- **SEARCH**: 100 requests/minute
- **UPDATE**: 50 requests/minute
- **DELETE**: 20 requests/minute
- **BATCH CREATE**: 10 requests/minute

---

## Notes

1. Tất cả dates được trả về dạng ISO 8601 format
2. Prices (list_price, standard_price) phải >= 0
3. Weight và Volume phải >= 0
4. Category, UOM phải tồn tại trong database
5. Pagination: `limit` tối đa 100, `offset` >= 0
6. Search: `name` sử dụng partial match (ilike)
7. Search: `default_code` và `barcode` sử dụng exact match
8. `qty_available` chỉ có giá trị nếu product được track inventory

---

## OpenAPI Schema

API này tự động generate OpenAPI schema. Truy cập:

```
http://your-odoo-server.com/api/v2/product_pydantic/_openapi.json
```

Hoặc xem trong Swagger UI (nếu có cài đặt).


