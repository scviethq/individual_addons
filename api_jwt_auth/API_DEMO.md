# API Demo - CRUD với res.partner

Module này cung cấp các API endpoints demo để CRUD (Create, Read, Update, Delete) với model `res.partner`, sử dụng JWT authentication.

## Endpoints

Tất cả các endpoints đều yêu cầu JWT authentication qua header:
```
Authorization: Bearer <jwt-token>
```

### 1. List Partners (GET)

Lấy danh sách partners với phân trang và tìm kiếm.

**Endpoint**: `GET /api/v1/partners`

**Query Parameters**:
- `limit`: Số lượng records (mặc định 20, tối đa 100)
- `offset`: Số lượng records bỏ qua (mặc định 0)
- `search`: Từ khóa tìm kiếm (tìm trong name, email)
- `domain`: Domain filter dạng JSON (ví dụ: `[["is_company", "=", true]]`)

**Ví dụ**:
```bash
curl -X GET "http://your-odoo-instance.com/api/v1/partners?limit=10&offset=0&search=John" \
  -H "Authorization: Bearer <jwt-token>"
```

**Response**:
```json
{
  "data": [
    {
      "id": 1,
      "name": "John Doe",
      "email": "john@example.com",
      "phone": "123456789",
      "mobile": "0987654321",
      "is_company": false,
      "street": "123 Main St",
      "city": "Ho Chi Minh",
      "country_id": 233,
      "country_name": "Vietnam"
    }
  ],
  "count": 100,
  "limit": 10,
  "offset": 0
}
```

### 2. Get Partner (GET)

Lấy thông tin chi tiết một partner.

**Endpoint**: `GET /api/v1/partners/<partner_id>`

**Ví dụ**:
```bash
curl -X GET "http://your-odoo-instance.com/api/v1/partners/1" \
  -H "Authorization: Bearer <jwt-token>"
```

**Response**:
```json
{
  "id": 1,
  "name": "John Doe",
  "email": "john@example.com",
  "phone": "123456789",
  "mobile": "0987654321",
  "is_company": false,
  "street": "123 Main St",
  "city": "Ho Chi Minh",
  "state_id": 1,
  "state_name": "Ho Chi Minh",
  "country_id": 233,
  "country_name": "Vietnam",
  "zip": "70000",
  "vat": "1234567890",
  "website": "https://example.com",
  "comment": "Notes about partner",
  "category_ids": [1, 2],
  "category_names": ["Customer", "VIP"]
}
```

### 3. Create Partner (POST)

Tạo partner mới.

**Endpoint**: `POST /api/v1/partners`

**Request Body**:
```json
{
  "name": "New Partner",
  "email": "newpartner@example.com",
  "phone": "123456789",
  "mobile": "0987654321",
  "is_company": false,
  "street": "456 New St",
  "city": "Hanoi",
  "zip": "10000",
  "country_id": 233,
  "state_id": 2,
  "vat": "9876543210",
  "website": "https://newpartner.com",
  "comment": "New partner notes",
  "category_ids": [1]
}
```

**Ví dụ**:
```bash
curl -X POST "http://your-odoo-instance.com/api/v1/partners" \
  -H "Authorization: Bearer <jwt-token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "New Partner",
    "email": "newpartner@example.com",
    "phone": "123456789",
    "is_company": false
  }'
```

**Response** (201 Created):
```json
{
  "id": 123,
  "name": "New Partner",
  "email": "newpartner@example.com",
  "phone": "123456789",
  "mobile": null,
  "is_company": false,
  "message": "Partner created successfully"
}
```

### 4. Update Partner (PUT)

Cập nhật thông tin partner.

**Endpoint**: `PUT /api/v1/partners/<partner_id>`

**Request Body** (chỉ gửi các field cần update):
```json
{
  "name": "Updated Name",
  "email": "updated@example.com",
  "phone": "999999999"
}
```

**Ví dụ**:
```bash
curl -X PUT "http://your-odoo-instance.com/api/v1/partners/1" \
  -H "Authorization: Bearer <jwt-token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Updated Name",
    "email": "updated@example.com"
  }'
```

**Response** (200 OK):
```json
{
  "id": 1,
  "name": "Updated Name",
  "email": "updated@example.com",
  "phone": "999999999",
  "mobile": null,
  "is_company": false,
  "message": "Partner updated successfully"
}
```

### 5. Delete Partner (DELETE)

Xóa partner.

**Endpoint**: `DELETE /api/v1/partners/<partner_id>`

**Ví dụ**:
```bash
curl -X DELETE "http://your-odoo-instance.com/api/v1/partners/1" \
  -H "Authorization: Bearer <jwt-token>"
```

**Response** (200 OK):
```json
{
  "message": "Partner deleted successfully",
  "id": 1
}
```

## Error Responses

Tất cả các endpoints có thể trả về các lỗi sau:

### 401 Unauthorized
```json
{
  "error": "Unauthorized",
  "message": "Missing or invalid Authorization header",
  "code": "MISSING_TOKEN"
}
```

### 400 Bad Request
```json
{
  "error": "Bad Request",
  "message": "Field 'name' is required",
  "code": "MISSING_NAME"
}
```

### 404 Not Found
```json
{
  "error": "Not Found",
  "message": "Partner with ID 999 not found",
  "code": "PARTNER_NOT_FOUND"
}
```

### 500 Internal Server Error
```json
{
  "error": "Internal Server Error",
  "message": "An error occurred while processing your request",
  "code": "INTERNAL_ERROR"
}
```

## Ví dụ sử dụng đầy đủ

### 1. Lấy JWT Token
```bash
# Lấy access token và refresh token
RESPONSE=$(curl -s -X POST "http://your-odoo-instance.com/api/v1/auth/token" \
  -H "Content-Type: application/json" \
  -d '{
    "public_key": "your-public-key",
    "secret_key": "your-secret-key"
  }')

# Extract access token
ACCESS_TOKEN=$(echo $RESPONSE | python3 -c "import sys, json; print(json.load(sys.stdin)['access_token'])")
```

### 2. List Partners
```bash
curl -X GET "http://your-odoo-instance.com/api/v1/partners?limit=10" \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

### 3. Create Partner
```bash
curl -X POST "http://your-odoo-instance.com/api/v1/partners" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Partner",
    "email": "test@example.com",
    "is_company": false
  }'
```

### 4. Update Partner
```bash
curl -X PUT "http://your-odoo-instance.com/api/v1/partners/1" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Updated Partner Name"
  }'
```

### 5. Delete Partner
```bash
curl -X DELETE "http://your-odoo-instance.com/api/v1/partners/1" \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

## Lưu ý

1. **JWT Token**: Tất cả các endpoints đều yêu cầu JWT token hợp lệ trong header `Authorization: Bearer <token>`
2. **Permissions**: Service sử dụng `sudo()` để bypass access rights. Trong production, nên thêm kiểm tra permissions phù hợp.
3. **Validation**: Các field được validate theo rules của Odoo model `res.partner`
4. **Error Handling**: Tất cả các lỗi đều được log và trả về dạng JSON với status code phù hợp

## Mở rộng

Bạn có thể tạo thêm các services tương tự cho các models khác bằng cách:

1. Tạo file mới trong thư mục `services/` (ví dụ: `product_service.py`)
2. Copy structure từ `partner_service.py`
3. Thay đổi model từ `res.partner` sang model bạn muốn
4. Điều chỉnh các fields và logic phù hợp













