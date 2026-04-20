# Quick Start Guide - Thiết lập nhanh API Authentication

Hướng dẫn nhanh để thiết lập và sử dụng API trong 5 phút.

## ⚡ Thiết lập nhanh (5 bước)

### Bước 1: Tạo JWT Validator (2 phút)

1. **Settings** → **Technical** → **JWT Validator** → **Create**
2. Điền:
   - **Name**: `api_keycloak`
   - **Signature Type**: `Secret`
   - **Secret Key**: `my-secret-key-12345678901234567890` (ít nhất 32 ký tự)
   - **Secret Algorithm**: `HS256`
   - **Audience**: `api,odoo`
   - **Issuer**: `http://your-odoo-server.com` (thay bằng domain thực tế)
   - **User ID Strategy**: `Static`
   - **Static User ID**: Chọn user admin (hoặc user bạn muốn)
3. **Save**

### Bước 2: Tạo OAuth Provider (1 phút)

1. **Settings** → **Technical** → **OAuth Providers** → **Create**
2. Điền:
   - **Name**: `Odoo API`
   - **Client ID**: `api-client-001`
   - **Authorization URL**: `http://your-odoo-server.com/auth_oauth/signin`
   - **UserInfo URL**: `http://your-odoo-server.com/api/v2/auth/userinfo`
   - **Scope**: `openid profile email`
   - **Enabled**: ✅
3. **Save**

### Bước 3: Lấy OAuth Token (1 phút)

**Cách 1: Sử dụng Helper Endpoint (Khuyến nghị)**

Mở browser và truy cập (thay `your_db` bằng tên database của bạn):
```
http://your-odoo-server.com/api/v2/auth/oauth/authorize?provider_name=Odoo%20API&redirect_uri=http://localhost/callback&db=your_db
```

Hoặc sử dụng provider ID:
```
http://your-odoo-server.com/api/v2/auth/oauth/authorize?provider_id=1&redirect_uri=http://localhost/callback&db=your_db
```

**Cách 2: Lấy OAuth URL trước**

```bash
curl "http://your-odoo-server.com/api/v2/auth/oauth/url?provider_name=Odoo%20API&db=your_db"
```

Copy `auth_url` từ response và mở trong browser.

**Sau khi authorize:**
- Đăng nhập với user có quyền
- Copy access token từ URL hash (phần sau `access_token=`)

### Bước 4: Đổi thành JWT Token (30 giây)

```bash
curl -X POST "http://your-odoo-server.com/api/v2/auth/token" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_OAUTH_TOKEN" \
  -d '{"validator_name": "api_keycloak"}'
```

Copy `access_token` và `refresh_token` từ response.

### Bước 5: Test API (30 giây)

```bash
curl -X GET "http://your-odoo-server.com/api/v2/customer/search?name=Test" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

✅ **Xong!** Bạn đã có thể sử dụng API.

---

## 📋 Checklist nhanh

- [ ] JWT Validator đã tạo với name `api_keycloak`
- [ ] OAuth Provider đã tạo và enabled
- [ ] Đã lấy được OAuth token
- [ ] Đã đổi thành JWT token
- [ ] Đã test API thành công

---

## 🔑 Các thông tin quan trọng

### JWT Validator Name
- Tên bạn đã đặt (ví dụ: `api_keycloak`)
- Dùng trong `validator_name` khi tạo token

### Secret Key
- Key bạn đã nhập trong JWT Validator
- ⚠️ Giữ bí mật!

### Client ID
- ID bạn đã đặt trong OAuth Provider
- Dùng trong OAuth flow

### API Endpoints
- Base URL: `http://your-odoo-server.com/api/v2/`
- Auth: `POST /api/v2/auth/token`
- Refresh: `POST /api/v2/auth/refresh`
- Customer: `GET /api/v2/customer/search`

---

## 🆘 Gặp lỗi?

### "JWT validator not found"
→ Kiểm tra lại tên validator trong **Settings > Technical > JWT Validator**

### "Invalid token"
→ Tạo lại token mới bằng refresh token

### "Rate limit exceeded"
→ Đợi một chút rồi thử lại

Xem chi tiết trong file **HUONG_DAN_THIET_LAP.md**

---

## 📚 Tài liệu đầy đủ

- **HUONG_DAN_THIET_LAP.md**: Hướng dẫn chi tiết từng bước
- **README.md**: Tài liệu tổng quan về module

