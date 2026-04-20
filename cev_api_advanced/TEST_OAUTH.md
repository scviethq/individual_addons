# Hướng dẫn Test OAuth Flow

File này hướng dẫn cách test toàn bộ OAuth flow bằng các script tự động.

## Cách sử dụng

### 1. Test cơ bản (2 bước đầu)

```bash
cd /Users/buzz/cev/odoo18/individual/cev_api_advanced

# Set các biến môi trường
export SERVER_URL="http://localhost:8069"
export DB_NAME="odoo"
export PROVIDER_NAME="Odoo API"

# Chạy test
./test_oauth_flow.sh
```

### 2. Test chi tiết (đầy đủ các bước)

```bash
# Set các biến môi trường
export SERVER_URL="http://localhost:8069"
export DB_NAME="odoo"
export PROVIDER_NAME="Odoo API"
export REDIRECT_URI="http://localhost/callback"
export JWT_VALIDATOR_NAME="api_keycloak"

# Chạy test
./test_oauth_detailed.sh
```

### 3. Test với OAuth Token (sau khi đã có token)

```bash
# Set OAuth token nếu đã có
export OAUTH_TOKEN="your_oauth_token_here"

# Chạy test
./test_oauth_detailed.sh
```

### 4. Test với Provider ID thay vì Provider Name

```bash
export PROVIDER_ID="1"  # ID của OAuth provider
# Không cần PROVIDER_NAME nếu đã có PROVIDER_ID

./test_oauth_detailed.sh
```

## Các biến môi trường

| Biến | Mô tả | Ví dụ | Bắt buộc |
|------|-------|-------|----------|
| `SERVER_URL` | URL của Odoo server | `http://localhost:8069` | Có |
| `DB_NAME` | Tên database | `odoo` | Có |
| `PROVIDER_NAME` | Tên OAuth provider | `Odoo API` | Có (hoặc PROVIDER_ID) |
| `PROVIDER_ID` | ID OAuth provider | `1` | Có (hoặc PROVIDER_NAME) |
| `REDIRECT_URI` | URI redirect sau khi authorize | `http://localhost/callback` | Không |
| `JWT_VALIDATOR_NAME` | Tên JWT validator | `api_keycloak` | Không |
| `OAUTH_TOKEN` | OAuth token để test bước 4 | `token_here` | Không |

## Các bước test

### Bước 1: Lấy OAuth URL
- Endpoint: `GET /api/v2/auth/oauth/url`
- Mục đích: Lấy authorization URL để redirect user
- Kỳ vọng: HTTP 200 với `auth_url` trong response

### Bước 2: Test Authorize Endpoint
- Endpoint: `GET /api/v2/auth/oauth/authorize`
- Mục đích: Kiểm tra endpoint redirect đến OAuth provider
- Kỳ vọng: HTTP 302/303 với Location header chứa OAuth URL

### Bước 3: Manual OAuth Flow
- Mở URL authorize trong browser
- Đăng nhập và authorize
- Copy access_token từ URL callback

### Bước 4: Đổi OAuth Token thành JWT
- Endpoint: `POST /api/v2/auth/token`
- Mục đích: Đổi OAuth token thành JWT token
- Kỳ vọng: HTTP 200 với `access_token` và `refresh_token` trong response

## Test từng bước riêng lẻ

### Test endpoint /api/v2/auth/oauth/url

```bash
curl "http://localhost:8069/api/v2/auth/oauth/url?provider_name=Odoo%20API&db=odoo" | jq
```

### Test endpoint /api/v2/auth/oauth/authorize

```bash
curl -I "http://localhost:8069/api/v2/auth/oauth/authorize?provider_name=Odoo%20API&db=odoo"
```

### Test endpoint /api/v2/auth/token

```bash
curl -X POST "http://localhost:8069/api/v2/auth/token" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_OAUTH_TOKEN" \
  -d '{"validator_name": "api_keycloak"}' | jq
```

## Debugging

### Xem log Odoo

```bash
# Nếu chạy Odoo bằng command line
tail -f /path/to/odoo/logs/odoo.log

# Hoặc nếu chạy bằng systemd
journalctl -u odoo -f
```

### Test với verbose output

```bash
curl -v "http://localhost:8069/api/v2/auth/oauth/url?provider_name=Odoo%20API&db=odoo"
```

### Test với debug mode

Thêm `set -x` vào đầu script để xem tất cả commands:

```bash
#!/bin/bash
set -x  # Debug mode
# ... rest of script
```

## Lỗi thường gặp

### "Database not specified or invalid"
- Kiểm tra biến `DB_NAME` đã set đúng chưa
- Kiểm tra database có tồn tại không

### "OAuth provider not found"
- Kiểm tra `PROVIDER_NAME` hoặc `PROVIDER_ID` đúng chưa
- Kiểm tra OAuth provider đã enabled chưa

### "Access denied"
- Có thể do `request.env` chưa được khởi tạo đúng với database
- Xem log Odoo để biết lỗi chi tiết

### "JWT validator not found"
- Kiểm tra JWT validator đã tạo chưa
- Kiểm tra `JWT_VALIDATOR_NAME` đúng chưa

## Kết quả mong đợi

Khi test thành công, bạn sẽ thấy:

```
✅ Lấy OAuth URL thành công!
✅ Redirect thành công!
✅ Tạo JWT token thành công!
```

## Ghi chú

- Script test chỉ test các endpoint, không thực hiện OAuth flow hoàn chỉnh trong browser
- Bước 3 (OAuth flow) cần thực hiện thủ công trong browser
- Cần có OAuth token từ bước 3 mới test được bước 4














