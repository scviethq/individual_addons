# API Documentation - Customer Pydantic Service

Tài liệu đầy đủ về Customer API sử dụng Pydantic v2.

## Base URL

```
http://your-odoo-server.com/api/v2/customer_pydantic/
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

### 1. CREATE - Tạo mới Customer

**POST** `/api/v2/customer_pydantic/` hoặc `/api/v2/customer_pydantic/create`

**Request Body:**
```json
{
  "name": "John Doe",
  "email": "john@example.com",
  "phone": "+1234567890",
  "mobile": "+1234567891",
  "street": "123 Main St",
  "street2": "Apt 4B",
  "city": "New York",
  "zip": "10001",
  "country_id": 233,
  "state_id": 27,
  "is_company": false,
  "comment": "Important customer"
}
```

**Response:** `200 OK`
```json
{
  "id": 1,
  "name": "John Doe",
  "email": "john@example.com",
  "phone": "+1234567890",
  "mobile": "+1234567891",
  "street": "123 Main St",
  "street2": "Apt 4B",
  "city": "New York",
  "zip": "10001",
  "country": {
    "id": 233,
    "name": "United States"
  },
  "state": {
    "id": 27,
    "name": "New York"
  },
  "is_company": false,
  "comment": "Important customer",
  "create_date": "2024-01-01T00:00:00",
  "write_date": "2024-01-01T00:00:00"
}
```

**Example:**
```bash
curl -X POST "http://your-odoo-server.com/api/v2/customer_pydantic/create" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "John Doe",
    "email": "john@example.com",
    "phone": "+1234567890",
    "city": "New York",
    "zip": "10001",
    "country_id": 233,
    "is_company": false
  }'
```

---

### 2. READ - Lấy thông tin Customer

**GET** `/api/v2/customer_pydantic/<id>` hoặc `/api/v2/customer_pydantic/<id>/get`

**Response:** `200 OK`
```json
{
  "id": 1,
  "name": "John Doe",
  "email": "john@example.com",
  "phone": "+1234567890",
  "mobile": "+1234567891",
  "street": "123 Main St",
  "street2": "Apt 4B",
  "city": "New York",
  "zip": "10001",
  "country": {
    "id": 233,
    "name": "United States"
  },
  "state": {
    "id": 27,
    "name": "New York"
  },
  "is_company": false,
  "comment": "Important customer",
  "create_date": "2024-01-01T00:00:00",
  "write_date": "2024-01-01T00:00:00"
}
```

**Example:**
```bash
curl -X GET "http://your-odoo-server.com/api/v2/customer_pydantic/1" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

**Error:** `404 Not Found` nếu customer không tồn tại

---

### 3. SEARCH - Tìm kiếm Customers

**GET** `/api/v2/customer_pydantic/search`

**Query Parameters:**
- `name` (optional): Tìm theo tên (partial match, case-insensitive)
- `email` (optional): Tìm theo email (exact match)
- `phone` (optional): Tìm theo phone hoặc mobile
- `city` (optional): Tìm theo city (partial match)
- `country_id` (optional): Filter theo country ID
- `state_id` (optional): Filter theo state ID
- `is_company` (optional): Filter theo is_company (true/false)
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
      "name": "John Doe",
      "email": "john@example.com",
      "phone": "+1234567890",
      "city": "New York",
      "is_company": false
    },
    {
      "id": 2,
      "name": "Jane Smith",
      "email": "jane@example.com",
      "phone": "+1234567891",
      "city": "Los Angeles",
      "is_company": false
    }
  ]
}
```

**Example:**
```bash
# Search by name
curl -X GET "http://your-odoo-server.com/api/v2/customer_pydantic/search?name=John&limit=10" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"

# Search by email
curl -X GET "http://your-odoo-server.com/api/v2/customer_pydantic/search?email=john@example.com" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"

# Search with multiple filters
curl -X GET "http://your-odoo-server.com/api/v2/customer_pydantic/search?city=New%20York&is_company=false&limit=50" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

---

### 4. UPDATE - Cập nhật Customer

**PUT** `/api/v2/customer_pydantic/<id>/update`

**Request Body:** (Tất cả fields đều optional)
```json
{
  "name": "John Updated",
  "email": "john.updated@example.com",
  "phone": "+9876543210",
  "city": "Boston",
  "zip": "02101"
}
```

**Response:** `200 OK`
```json
{
  "id": 1,
  "name": "John Updated",
  "email": "john.updated@example.com",
  "phone": "+9876543210",
  "mobile": "+1234567891",
  "street": "123 Main St",
  "street2": "Apt 4B",
  "city": "Boston",
  "zip": "02101",
  "country": {
    "id": 233,
    "name": "United States"
  },
  "state": null,
  "is_company": false,
  "comment": "Important customer",
  "create_date": "2024-01-01T00:00:00",
  "write_date": "2024-01-01T01:00:00"
}
```

**Example:**
```bash
curl -X PUT "http://your-odoo-server.com/api/v2/customer_pydantic/1/update" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "john.updated@example.com",
    "phone": "+9876543210"
  }'
```

**Error:** 
- `404 Not Found` nếu customer không tồn tại
- `400 Bad Request` nếu validation failed

---

### 5. DELETE - Xóa Customer

**DELETE** `/api/v2/customer_pydantic/<id>/delete`

**Response:** `200 OK`
```json
{
  "success": true,
  "message": "Customer with ID 1 deleted successfully",
  "deleted_id": 1
}
```

**Example:**
```bash
curl -X DELETE "http://your-odoo-server.com/api/v2/customer_pydantic/1/delete" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

**Error:**
- `404 Not Found` nếu customer không tồn tại
- `403 Forbidden` nếu không có quyền xóa

---

### 6. BATCH CREATE - Tạo nhiều Customers

**POST** `/api/v2/customer_pydantic/batch/create`

**Request Body:**
```json
[
  {
    "name": "Customer 1",
    "email": "customer1@example.com",
    "phone": "+1111111111",
    "city": "New York"
  },
  {
    "name": "Customer 2",
    "email": "customer2@example.com",
    "phone": "+2222222222",
    "city": "Los Angeles"
  }
]
```

**Response:** `200 OK`
```json
[
  {
    "id": 1,
    "name": "Customer 1",
    "email": "customer1@example.com",
    "phone": "+1111111111",
    "city": "New York",
    ...
  },
  {
    "id": 2,
    "name": "Customer 2",
    "email": "customer2@example.com",
    "phone": "+2222222222",
    "city": "Los Angeles",
    ...
  }
]
```

**Example:**
```bash
curl -X POST "http://your-odoo-server.com/api/v2/customer_pydantic/batch/create" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '[
    {
      "name": "Customer 1",
      "email": "customer1@example.com",
      "city": "New York"
    },
    {
      "name": "Customer 2",
      "email": "customer2@example.com",
      "city": "Los Angeles"
    }
  ]'
```

**Limits:**
- Minimum: 1 customer
- Maximum: 100 customers per request

---

## Validation Rules

### CustomerCreate
- `name`: Required, 1-255 characters
- `email`: Optional, must be valid email format if provided
- `phone`: Optional, max 32 characters
- `mobile`: Optional, max 32 characters
- `street`: Optional, max 255 characters
- `street2`: Optional, max 255 characters
- `city`: Optional, max 255 characters
- `zip`: Optional, max 24 characters
- `country_id`: Optional, must exist in database
- `state_id`: Optional, must exist in database
- `is_company`: Optional, default: false
- `comment`: Optional

### CustomerUpdate
- Tất cả fields đều optional
- Validation rules giống CustomerCreate

### CustomerSearchParam
- `name`: Optional, max 255 characters
- `email`: Optional, max 255 characters
- `phone`: Optional, max 32 characters
- `city`: Optional, max 255 characters
- `country_id`: Optional
- `state_id`: Optional
- `is_company`: Optional (true/false)
- `limit`: Optional, 1-100, default: 20
- `offset`: Optional, >= 0, default: 0

---

## Error Responses

### 400 Bad Request
```json
{
  "error": "Validation error",
  "message": "Invalid email format"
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
  "message": "Customer with ID 999 not found"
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
2. Email validation: Phải chứa ký tự `@`
3. Country và State phải tồn tại trong database
4. Pagination: `limit` tối đa 100, `offset` >= 0
5. Search: `name` và `city` sử dụng partial match (ilike)
6. Search: `email` sử dụng exact match
7. Search: `phone` tìm trong cả `phone` và `mobile` fields

---

## OpenAPI Schema

API này tự động generate OpenAPI schema. Truy cập:

```
http://your-odoo-server.com/api/v2/customer_pydantic/_openapi.json
```

Hoặc xem trong Swagger UI (nếu có cài đặt).

