# API JWT Authentication Module

Module Odoo cung cấp hệ thống xác thực API key và JWT (JSON Web Tokens) cho các API endpoints.

## Tính năng

- ✅ Quản lý cặp Public/Secret API keys cho từng user
- ✅ Hash secret key an toàn bằng bcrypt hoặc werkzeug.security
- ✅ Endpoint đổi API keys lấy JWT access token (thời hạn ngắn)
- ✅ **Refresh Token mechanism** - Lấy JWT mới mà không cần gửi lại API keys
- ✅ JWT authentication middleware/decorator cho các API endpoints
- ✅ Giao diện quản lý API keys trong Odoo
- ✅ Bảo mật: Không hiển thị secret key sau khi tạo

## Cài đặt

### 1. Cài đặt thư viện Python

Module yêu cầu thư viện `pyjwt`. Cài đặt bằng lệnh:

```bash
pip install pyjwt
```

Hoặc nếu muốn sử dụng bcrypt để hash secret key (tùy chọn, khuyến nghị):

```bash
pip install pyjwt bcrypt
```

### 2. Cài đặt module trong Odoo

1. Đảm bảo module nằm trong thư mục addons của Odoo (hoặc thêm vào addons path)
2. Cập nhật app list trong Odoo
3. Cài đặt module "API JWT Authentication"

### 3. Cấu hình JWT Secret (Khuyến nghị cho Production)

Trong Odoo, vào **Settings > Technical > Parameters > System Parameters** và tạo:

- **Key**: `api_jwt_auth.jwt_secret`
- **Value**: Một secret key mạnh (ví dụ: generate bằng `secrets.token_urlsafe(64)`)

Hoặc có thể cấu hình thời gian hết hạn JWT:

- **Key**: `api_jwt_auth.jwt_expiration_minutes`
- **Value**: `15` (mặc định là 15 phút)

## Sử dụng

### 1. Tạo API Key

1. Đăng nhập vào Odoo
2. Vào **Settings > Users & Companies > My API Keys** (hoặc **Settings > Technical > API Keys**)
3. Click **Create** để tạo API key mới
4. Điền thông tin:
   - **Name**: Tên mô tả cho API key
   - **User**: User sở hữu API key (mặc định là user hiện tại)
   - **Expiration Date**: Ngày hết hạn (tùy chọn)
5. Click **Save**
6. **QUAN TRỌNG**: Secret key sẽ hiển thị một lần duy nhất. Hãy lưu lại ngay!

### 2. Lấy JWT Token

Sử dụng API key để đổi lấy JWT token:

```bash
curl -X POST http://your-odoo-instance.com/api/v1/auth/token \
  -H "Content-Type: application/json" \
  -d '{
    "public_key": "your-public-key-here",
    "secret_key": "your-secret-key-here"
  }'
```

Response:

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

**Lưu ý**: Response bao gồm cả `refresh_token` để refresh access token mà không cần gửi lại API keys.

### 3. Refresh JWT Token (Khi token hết hạn)

Khi access token hết hạn, sử dụng refresh token để lấy token mới:

```bash
curl -X POST http://your-odoo-instance.com/api/v1/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{
    "refresh_token": "your-refresh-token-here"
  }'
```

Response:

```json
{
  "access_token": "new-jwt-token-here...",
  "token_type": "Bearer",
  "expires_in": 900,
  "expires_at": "2024-01-01T12:30:00"
}
```

### 4. Sử dụng JWT Token để truy cập API

Sử dụng JWT token trong header `Authorization`:

```bash
curl -X GET http://your-odoo-instance.com/api/v1/data \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

Response:

```json
{
  "user_id": 1,
  "user_name": "Administrator",
  "public_key": "your-public-key",
  "partners": [...],
  "message": "Đây là endpoint mẫu yêu cầu JWT authentication"
}
```

## Tích hợp vào API Endpoints khác

Để bảo vệ API endpoint của bạn bằng JWT authentication, sử dụng decorator `@jwt_required`:

```python
from odoo import http
from odoo.http import request
from odoo.addons.api_jwt_auth.controllers.main import jwt_required

class MyCustomController(http.Controller):
    
    @http.route('/api/v1/my-endpoint', type='http', auth='none', methods=['GET'], csrf=False)
    @jwt_required
    def my_endpoint(self, **kwargs):
        # JWT đã được xác minh, có thể truy cập:
        user_id = request.jwt_user_id
        public_key = request.jwt_public_key
        
        # Logic của bạn ở đây
        return request.make_json_response({
            'message': 'Success',
            'user_id': user_id
        })
```

## Cấu trúc Module

```
api_jwt_auth/
├── __init__.py
├── __manifest__.py
├── README.md
├── controllers/
│   ├── __init__.py
│   └── main.py          # Controller với endpoints /api/v1/auth/token, /api/v1/auth/refresh và /api/v1/data
├── models/
│   ├── __init__.py
│   └── api_key.py       # Model api.key để lưu trữ API keys
├── security/
│   └── ir.model.access.csv  # Security rules
└── views/
    └── api_key_views.xml     # Views cho quản lý API keys
```

## Bảo mật

### Best Practices

1. **JWT Secret Key**: Luôn thay đổi JWT secret key mặc định trong production
2. **HTTPS**: Luôn sử dụng HTTPS trong production
3. **Secret Key**: Không bao giờ chia sẻ secret key, chỉ lưu trữ ở nơi an toàn
4. **Token Expiration**: JWT access token có thời hạn ngắn (mặc định 15 phút)
5. **Refresh Token**: Refresh token có thời hạn dài hơn (30 ngày) - sử dụng để refresh access token
6. **API Key Expiration**: Thiết lập expiration date cho API keys khi không còn sử dụng
7. **Revoke Keys**: Vô hiệu hóa API keys ngay khi phát hiện bị lộ

### Lưu ý

- Secret key chỉ hiển thị một lần duy nhất khi tạo API key
- Secret key được hash bằng bcrypt (nếu có) hoặc werkzeug.security trước khi lưu
- JWT token chứa thông tin user_id, public_key và thời gian hết hạn
- JWT được ký bằng thuật toán HS256

## Troubleshooting

### Lỗi "Invalid API key or secret key"

- Kiểm tra public_key và secret_key có đúng không
- Kiểm tra API key có đang active không (`is_active = True`)
- Kiểm tra API key có hết hạn chưa (`expiration_date`)

### Lỗi "Token has expired"

- JWT token đã hết hạn (mặc định 15 phút)
- **Giải pháp**: Gọi endpoint `/api/v1/auth/refresh` với refresh token để lấy access token mới
- Chỉ cần gọi lại `/api/v1/auth/token` với API keys khi refresh token cũng hết hạn (30 ngày)

### Lỗi "Missing or invalid Authorization header"

- Đảm bảo header có format: `Authorization: Bearer <token>`
- Không có khoảng trắng thừa trong header

## Phát triển

### Thêm Endpoint mới với JWT Authentication

```python
from odoo.addons.api_jwt_auth.controllers.main import jwt_required

@http.route('/api/v1/my-new-endpoint', type='http', auth='none', methods=['POST'], csrf=False)
@jwt_required
def my_new_endpoint(self, **kwargs):
    # request.jwt_user_id - User ID từ JWT
    # request.jwt_public_key - Public key từ JWT
    # request.jwt_payload - Toàn bộ JWT payload
    
    # Your code here
    pass
```

## License

LGPL-3

## Tác giả

CEV
