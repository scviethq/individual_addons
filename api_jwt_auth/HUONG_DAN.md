# Hướng Dẫn Sử Dụng Module API JWT Authentication

## Cài Đặt

### 1. Cài đặt thư viện Python

```bash
pip install pyjwt
```

Hoặc với bcrypt (khuyến nghị):

```bash
pip install pyjwt bcrypt
```

### 2. Cài đặt module trong Odoo

1. Đảm bảo module nằm trong thư mục `individual/api_jwt_auth`
2. Cập nhật app list: **Apps > Update Apps List**
3. Tìm và cài đặt module **"API JWT Authentication"**

## Sử Dụng

### Bước 1: Tạo API Key

1. Đăng nhập vào Odoo
2. Vào **Settings > Users & Companies > My API Keys**
3. Click **Create** để tạo API key mới
4. Điền thông tin:
   - **Name**: Tên mô tả (ví dụ: "Production API Key")
   - **User**: User sở hữu (mặc định là bạn)
   - **Expiration Date**: Ngày hết hạn (tùy chọn)
5. Click **Save**
6. **QUAN TRỌNG**: Secret key sẽ hiển thị một lần duy nhất. Hãy copy và lưu lại ngay!
7. Sau khi đã copy secret key, click **"Đã lưu secret key - Xóa khỏi màn hình"**

### Bước 2: Lấy JWT Token

Sử dụng cặp Public/Secret key để đổi lấy JWT token:

```bash
curl -X POST http://your-odoo-instance.com/api/v1/auth/token \
  -H "Content-Type: application/json" \
  -d '{
    "public_key": "your-public-key-here",
    "secret_key": "your-secret-key-here"
  }'
```

Response sẽ trả về cả `access_token` và `refresh_token`:

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "refresh-token-here...",
  "token_type": "Bearer",
  "expires_in": 900,
  "expires_at": "2024-01-01T12:15:00",
  "refresh_expires_at": "2024-01-31T12:00:00"
}
```

**Lưu ý**: Hãy lưu lại cả `refresh_token` để có thể refresh access token sau này.

### Bước 3: Refresh JWT Token (Khi token hết hạn)

Khi access token hết hạn (sau 15 phút), bạn có thể refresh mà không cần gửi lại API keys:

```bash
curl -X POST http://your-odoo-instance.com/api/v1/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{
    "refresh_token": "your-refresh-token-here"
  }'
```

Response trả về access token mới:

```json
{
  "access_token": "new-jwt-token-here...",
  "token_type": "Bearer",
  "expires_in": 900,
  "expires_at": "2024-01-01T12:30:00"
}
```

**Lưu ý**: Refresh token có thời hạn 30 ngày. Khi refresh token hết hạn, bạn cần gọi lại `/api/v1/auth/token` với API keys để lấy cả access token và refresh token mới.

### Bước 4: Sử dụng JWT Token

Sử dụng JWT token trong header `Authorization` để truy cập các API endpoints:

```bash
curl -X GET http://your-odoo-instance.com/api/v1/data \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

## Ví Dụ Sử Dụng Script Test

Sử dụng file `test_api.sh` để test nhanh:

```bash
cd individual/api_jwt_auth
./test_api.sh http://localhost:8069 your-public-key your-secret-key
```

## Tích Hợp Vào API Endpoints Khác

Để bảo vệ API endpoint của bạn bằng JWT, sử dụng decorator `@jwt_required`:

```python
from odoo import http
from odoo.http import request
from odoo.addons.api_jwt_auth.controllers.main import jwt_required

class MyController(http.Controller):
    
    @http.route('/api/v1/my-endpoint', type='http', auth='none', methods=['GET'], csrf=False)
    @jwt_required
    def my_endpoint(self, **kwargs):
        # JWT đã được xác minh
        user_id = request.jwt_user_id
        public_key = request.jwt_public_key
        
        # Logic của bạn
        return request.make_json_response({
            'message': 'Success',
            'user_id': user_id
        })
```

## Cấu Hình JWT Secret (Production)

**QUAN TRỌNG**: Thay đổi JWT secret key mặc định trong production!

1. Vào **Settings > Technical > Parameters > System Parameters**
2. Tạo parameter mới:
   - **Key**: `api_jwt_auth.jwt_secret`
   - **Value**: Một secret key mạnh (ví dụ: generate bằng Python `secrets.token_urlsafe(64)`)

Hoặc cấu hình thời gian hết hạn JWT:

- **Key**: `api_jwt_auth.jwt_expiration_minutes`
- **Value**: `15` (mặc định 15 phút)

## Lưu Ý Bảo Mật

1. ✅ **Luôn sử dụng HTTPS** trong production
2. ✅ **Thay đổi JWT secret key** mặc định
3. ✅ **Không chia sẻ secret key** với bất kỳ ai
4. ✅ **Thiết lập expiration date** cho API keys
5. ✅ **Vô hiệu hóa API keys** ngay khi phát hiện bị lộ
6. ✅ **JWT access token có thời hạn ngắn** (15 phút) - sử dụng refresh token để lấy token mới
7. ✅ **Refresh token có thời hạn dài** (30 ngày) - lưu trữ an toàn

## Troubleshooting

### Lỗi "Invalid API key or secret key"

- Kiểm tra public_key và secret_key có đúng không
- Kiểm tra API key có đang active không
- Kiểm tra API key có hết hạn chưa

### Lỗi "Token has expired"

- JWT access token đã hết hạn (mặc định 15 phút)
- **Giải pháp**: Gọi `/api/v1/auth/refresh` với refresh token để lấy access token mới
- Chỉ cần gọi lại `/api/v1/auth/token` với API keys khi refresh token cũng hết hạn (30 ngày)

### Lỗi "Invalid or expired refresh token"

- Refresh token đã hết hạn (30 ngày) hoặc không hợp lệ
- Gọi lại `/api/v1/auth/token` với API keys để lấy cả access token và refresh token mới

### Lỗi "Missing or invalid Authorization header"

- Đảm bảo header có format: `Authorization: Bearer <token>`
- Không có khoảng trắng thừa

## Cấu Trúc Module

```
api_jwt_auth/
├── __init__.py
├── __manifest__.py
├── README.md
├── HUONG_DAN.md (file này)
├── test_api.sh
├── controllers/
│   ├── __init__.py
│   └── main.py          # Endpoints /api/v1/auth/token, /api/v1/auth/refresh và /api/v1/data
├── models/
│   ├── __init__.py
│   └── api_key.py       # Model api.key
├── security/
│   └── ir.model.access.csv
└── views/
    └── api_key_views.xml
```
