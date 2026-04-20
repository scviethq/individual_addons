# Hướng dẫn Thiết lập Authentication cho CEV API Advanced

Hướng dẫn chi tiết từng bước để thiết lập authentication và sử dụng API sau khi đã cài đặt module. Tất cả các bước đều thực hiện qua Odoo interface, không cần sửa code.

## Yêu cầu trước khi bắt đầu

- ✅ Đã cài đặt module `cev_api_advanced`
- ✅ Đang đăng nhập với quyền Administrator
- ✅ Đã cài đặt các dependencies: `base_rest`, `base_rest_auth_jwt`, `base_rest_auth_api_key`, `auth_jwt`, `auth_api_key`

---

## BƯỚC 1: Tạo JWT Validator

JWT Validator là thành phần quan trọng nhất để xác thực JWT tokens.

### 1.1. Truy cập JWT Validator

1. Vào menu **Settings** (⚙️)
2. Kích hoạt **Developer Mode** (nếu chưa bật):
   - Click vào avatar ở góc trên bên phải
   - Chọn **Activate Developer Mode**
3. Vào **Settings > Technical > JWT Validator**

### 1.2. Tạo JWT Validator mới

1. Click nút **Create** để tạo validator mới
2. Điền các thông tin sau:

#### Thông tin cơ bản:
- **Name**: `api_keycloak` (hoặc tên bạn muốn, nhưng phải là valid Python identifier)
  - ⚠️ **Lưu ý**: Tên này sẽ được dùng trong code, ví dụ: `jwt_api_keycloak`
  
- **Signature Type**: Chọn **Secret** (đơn giản hơn) hoặc **Public key** (bảo mật hơn)
  - Khuyến nghị: Chọn **Secret** cho lần đầu

#### Nếu chọn Signature Type = Secret:
- **Secret Key**: Nhập một secret key mạnh (ít nhất 32 ký tự)
  - Ví dụ: `my-super-secret-key-for-api-authentication-2024`
  - ⚠️ **QUAN TRỌNG**: Giữ bí mật key này, không chia sẻ với ai!
  
- **Secret Algorithm**: Chọn **HS256** (mặc định, an toàn và phổ biến)

#### Nếu chọn Signature Type = Public key:
- **Public Key JWK URI**: URL để lấy public key (ví dụ: Keycloak JWK endpoint)
- **Public Key Algorithm**: Chọn **RS256** (mặc định)

#### Cấu hình Audience và Issuer:
- **Audience**: Nhập danh sách audience, phân cách bằng dấu phẩy
  - Ví dụ: `api,odoo,cev-api`
  - ⚠️ **Lưu ý**: JWT token phải có `aud` claim khớp với một trong các giá trị này
  
- **Issuer**: Nhập issuer URL
  - Ví dụ: `http://your-odoo-server.com` hoặc `https://your-odoo-server.com`
  - ⚠️ **Lưu ý**: JWT token phải có `iss` claim khớp với giá trị này

#### Cấu hình User:
- **User ID Strategy**: Chọn **Static**
- **Static User ID**: Chọn user sẽ được sử dụng khi authenticate
  - Khuyến nghị: Chọn user có quyền phù hợp (không nhất thiết admin)
  - ⚠️ **Lưu ý**: User này sẽ có quyền truy cập tất cả API endpoints được bảo vệ bởi JWT này

#### Cấu hình Partner (Optional):
- **Partner ID Strategy**: Để trống hoặc chọn **From email claim**
- **Partner ID Required**: Bỏ chọn (trừ khi bạn muốn bắt buộc)

#### Cookie Settings (Optional):
- **Cookie Enabled**: Bỏ chọn (không cần cho API)
- Các trường cookie khác có thể bỏ qua

### 1.3. Lưu JWT Validator

1. Click **Save**
2. Ghi nhớ **Name** của validator (ví dụ: `api_keycloak`)

---

## BƯỚC 2: Tạo OAuth Provider (Nếu muốn dùng OAuth)

OAuth Provider cho phép ứng dụng bên ngoài đăng nhập vào Odoo và lấy access token.

### 2.1. Truy cập OAuth Provider

1. Vào **Settings > Technical > OAuth Providers**

### 2.2. Tạo OAuth Provider mới

1. Click nút **Create**
2. Điền các thông tin:

#### Thông tin cơ bản:
- **Name**: `Odoo API Provider` (hoặc tên bạn muốn)
- **Client ID**: Nhập một ID duy nhất cho ứng dụng của bạn
  - Ví dụ: `cev-api-client-001`
  - ⚠️ **Lưu ý**: Client ID này sẽ được dùng trong OAuth flow

#### OAuth Endpoints:
- **Authorization URL**: `http://your-odoo-server.com/auth_oauth/signin`
  - Thay `your-odoo-server.com` bằng domain thực tế của bạn
  
- **UserInfo URL**: `http://your-odoo-server.com/api/v2/auth/userinfo`
  - URL này đã được tạo sẵn trong module
  
- **Scope**: `openid profile email`
  - Scope mặc định, đủ cho hầu hết các trường hợp

#### Cấu hình khác:
- **Enabled**: ✅ Bật (check)
- **CSS Class**: Để mặc định hoặc tùy chỉnh
- **Login button label**: `Login with Odoo` (hoặc tùy chỉnh)
- **Sequence**: Để mặc định (10)

### 2.3. Lưu OAuth Provider

1. Click **Save**
2. Ghi nhớ **Client ID** và **Name**

---

## BƯỚC 3: Tạo API Key (Nếu muốn dùng API Key Authentication)

API Key là phương thức authentication đơn giản, phù hợp cho server-to-server communication.

### 3.1. Truy cập API Key

1. Vào **Settings > Technical > API Keys**

### 3.2. Tạo API Key mới

1. Click nút **Create**
2. Điền các thông tin:

- **Name**: `API Key for External Service` (hoặc tên mô tả)
- **Key**: Để trống (Odoo sẽ tự động generate) hoặc nhập key tùy chỉnh
  - ⚠️ **Lưu ý**: Nếu để trống, sau khi save sẽ hiển thị key được generate
  - ⚠️ **QUAN TRỌNG**: Copy và lưu key ngay sau khi tạo, không thể xem lại sau!
  
- **User**: Chọn user sẽ được sử dụng khi authenticate với API key này
  - Khuyến nghị: Tạo user riêng cho API (không dùng admin)
  - User này cần có quyền phù hợp để truy cập các API endpoints

### 3.3. Lưu và lấy API Key

1. Click **Save**
2. **NGAY LẬP TỨC**: Copy API Key và lưu vào nơi an toàn
   - Key sẽ hiển thị dạng: `odoo_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx`
3. ⚠️ **CẢNH BÁO**: Sau khi đóng form, bạn sẽ không thể xem lại key này!

---

## BƯỚC 4: Cấu hình System Parameters

Cấu hình các thông số cho rate limiting và token management.

### 4.1. Truy cập System Parameters

1. Vào **Settings > Technical > Parameters > System Parameters**

### 4.2. Kiểm tra/Cập nhật các parameters

Tìm và cập nhật các parameters sau (nếu chưa có thì tạo mới):

#### Rate Limiting:
- **Key**: `api.advanced.rate_limit_per_minute`
- **Value**: `100` (hoặc giá trị phù hợp với nhu cầu)

- **Key**: `api.advanced.rate_limit_per_hour`
- **Value**: `1000` (hoặc giá trị phù hợp)

#### Token Rotation:
- **Key**: `api.advanced.rotate_token_on_refresh`
- **Value**: `False` (để `True` nếu muốn rotate token mỗi lần refresh)

#### Audit Log Retention:
- **Key**: `api.advanced.audit_log_retention_days`
- **Value**: `90` (số ngày giữ log, sau đó tự động xóa)

### 4.3. Tạo System Parameter mới (nếu chưa có)

1. Click **Create**
2. Điền **Key** và **Value**
3. Click **Save**

---

## BƯỚC 5: Cấu hình User Settings (Optional)

Cấu hình rate limit riêng cho từng user.

### 5.1. Truy cập User Settings

1. Vào **Settings > Users & Companies > Users**
2. Chọn user bạn muốn cấu hình (user được dùng trong JWT validator hoặc API key)

### 5.2. Cấu hình API Settings

1. Mở form user
2. Tìm tab **API Settings** (nếu có) hoặc scroll xuống phần mở rộng
3. Điền các thông tin:

- **Rate Limit (per minute)**: Số requests tối đa mỗi phút cho user này
  - Để trống để dùng giá trị global
  
- **Rate Limit (per hour)**: Số requests tối đa mỗi giờ
  - Để trống để dùng giá trị global
  
- **IP Whitelist**: Danh sách IP được phép, phân cách bằng dấu phẩy
  - Ví dụ: `192.168.1.1, 10.0.0.1`
  - Để trống để cho phép tất cả IP

4. Click **Save**

---

## BƯỚC 6: Kiểm tra Cấu hình

### 6.1. Kiểm tra JWT Validator

1. Vào **Settings > Technical > JWT Validator**
2. Tìm validator bạn vừa tạo
3. Verify các thông tin:
   - ✅ Name đúng
   - ✅ Secret Key đã điền (nếu dùng Secret)
   - ✅ Audience và Issuer đã điền
   - ✅ Static User ID đã chọn

### 6.2. Kiểm tra OAuth Provider (nếu có)

1. Vào **Settings > Technical > OAuth Providers**
2. Verify:
   - ✅ Enabled = True
   - ✅ Client ID đã điền
   - ✅ Authorization URL đúng

### 6.3. Kiểm tra API Key (nếu có)

1. Vào **Settings > Technical > API Keys**
2. Verify:
   - ✅ User đã chọn
   - ✅ Key đã được lưu an toàn

---

## BƯỚC 7: Test API

### 7.1. Test với OAuth Token (Nếu dùng OAuth)

#### Bước 7.1.1: Lấy OAuth Token

**⚠️ LƯU Ý**: Không thể truy cập trực tiếp `/auth_oauth/signin` mà không có `state` parameter. Sử dụng một trong các cách sau:

**Cách 1: Sử dụng Helper Endpoint (Khuyến nghị - Đơn giản nhất)**

1. Mở browser và truy cập helper endpoint (thay `your_db` bằng tên database của bạn):
```
http://your-odoo-server.com/api/v2/auth/oauth/authorize?provider_name=Odoo%20API%20Provider&redirect_uri=http://localhost/callback&db=your_db
```

   Hoặc sử dụng provider ID (tìm ID trong Settings > Technical > OAuth Providers):
```
http://your-odoo-server.com/api/v2/auth/oauth/authorize?provider_id=1&redirect_uri=http://localhost/callback&db=your_db
```

   ⚠️ **Lưu ý**: Nếu bạn đã đăng nhập vào Odoo, có thể bỏ qua parameter `db` vì nó sẽ tự động lấy từ session.

2. Helper endpoint sẽ tự động tạo `state` parameter đúng cách và redirect bạn đến OAuth provider
3. Đăng nhập với user có quyền
4. Sau khi đăng nhập, bạn sẽ được redirect với access token trong URL hash
5. Copy access token từ URL (phần sau `access_token=`)

**Cách 2: Lấy OAuth URL trước (Cho automation)**

1. Gọi API để lấy OAuth URL (thay `your_db` bằng tên database):
```bash
curl "http://your-odoo-server.com/api/v2/auth/oauth/url?provider_name=Odoo%20API%20Provider&db=your_db"
```

2. Response sẽ có dạng:
```json
{
  "auth_url": "http://your-odoo-server.com/auth_oauth/signin?response_type=token&client_id=...&state=...",
  "provider_id": 1,
  "provider_name": "Odoo API Provider"
}
```

3. Copy `auth_url` và mở trong browser
4. Đăng nhập và lấy access token

**Cách 3: Sử dụng Login Page của Odoo (Nếu có OAuth button)**

1. Truy cập login page: `http://your-odoo-server.com/web/login`
2. Click vào OAuth provider button (nếu có)
3. Đăng nhập và lấy token

#### Bước 7.1.2: Đổi OAuth Token thành JWT Token

Sử dụng curl hoặc Postman:

```bash
curl -X POST "http://your-odoo-server.com/api/v2/auth/token" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_OAUTH_TOKEN" \
  -d '{
    "validator_name": "api_keycloak",
    "expires_in": 3600,
    "refresh_expires_in": 2592000
  }'
```

Response sẽ có dạng:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "refresh_token_string_here",
  "token_type": "Bearer",
  "expires_in": 3600,
  "refresh_expires_in": 2592000
}
```

#### Bước 7.1.3: Test API với JWT Token

```bash
curl -X GET "http://your-odoo-server.com/api/v2/customer/search?name=Test" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

### 7.2. Test với API Key

```bash
curl -X GET "http://your-odoo-server.com/api/v2/customer/search?name=Test" \
  -H "X-API-Key: YOUR_API_KEY"
```

### 7.3. Test Refresh Token

```bash
curl -X POST "http://your-odoo-server.com/api/v2/auth/refresh" \
  -H "Content-Type: application/json" \
  -d '{
    "refresh_token": "YOUR_REFRESH_TOKEN",
    "expires_in": 3600
  }'
```

---

## BƯỚC 8: Xem Audit Logs

Sau khi test API, bạn có thể xem logs:

1. Vào **Settings > Technical > API Audit Logs**
2. Bạn sẽ thấy tất cả các API calls đã được log
3. Có thể filter theo:
   - User
   - Endpoint
   - Response status
   - Timestamp
   - Suspicious activity

---

## BƯỚC 9: Quản lý Tokens

### 9.1. Xem danh sách tokens

1. Vào **Settings > Technical > API Tokens**
2. Bạn sẽ thấy tất cả tokens đã tạo
3. Có thể xem:
   - User
   - Expiration dates
   - Last used
   - IP address
   - Rotation count

### 9.2. Revoke token (qua API)

```bash
curl -X POST "http://your-odoo-server.com/api/v2/auth/revoke" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "refresh_token": "TOKEN_TO_REVOKE"
  }'
```

---

## Troubleshooting

### Lỗi: "JWT validator not found"

**Nguyên nhân**: Tên validator không đúng hoặc chưa được tạo

**Giải pháp**:
1. Kiểm tra lại tên validator trong **Settings > Technical > JWT Validator**
2. Đảm bảo tên khớp với `validator_name` trong request
3. Đảm bảo validator đã được lưu

### Lỗi: "Invalid token" hoặc "Token expired"

**Nguyên nhân**: JWT token không hợp lệ hoặc đã hết hạn

**Giải pháp**:
1. Tạo token mới bằng refresh token
2. Kiểm tra expiration time trong token
3. Verify secret key trong validator

### Lỗi: "Rate limit exceeded"

**Nguyên nhân**: Vượt quá số lượng requests cho phép

**Giải pháp**:
1. Đợi một chút rồi thử lại
2. Tăng rate limit trong system parameters
3. Kiểm tra audit logs để xem request patterns

### Lỗi: "IP address not allowed"

**Nguyên nhân**: IP của bạn không nằm trong whitelist

**Giải pháp**:
1. Thêm IP của bạn vào whitelist trong user settings
2. Hoặc thêm vào token's allowed_ips (nếu có quyền)

### Lỗi: "Unauthorized" hoặc 403

**Nguyên nhân**: User không có quyền truy cập

**Giải pháp**:
1. Kiểm tra user trong JWT validator hoặc API key có quyền phù hợp
2. Kiểm tra security rules trong **Settings > Technical > Security > Record Rules**
3. Kiểm tra access rights trong **Settings > Technical > Security > Access Rights**

---

## Checklist Hoàn thành

Sau khi hoàn thành tất cả các bước, bạn nên có:

- ✅ JWT Validator đã tạo và cấu hình đúng
- ✅ OAuth Provider đã tạo (nếu cần)
- ✅ API Key đã tạo và lưu an toàn (nếu cần)
- ✅ System parameters đã cấu hình
- ✅ User settings đã cấu hình (nếu cần)
- ✅ Đã test thành công API với JWT token
- ✅ Đã test refresh token
- ✅ Đã xem được audit logs
- ✅ Đã quản lý được tokens

---

## Tóm tắt các URL quan trọng

- **JWT Validator**: `Settings > Technical > JWT Validator`
- **OAuth Providers**: `Settings > Technical > OAuth Providers`
- **API Keys**: `Settings > Technical > API Keys`
- **System Parameters**: `Settings > Technical > Parameters > System Parameters`
- **API Tokens**: `Settings > Technical > API Tokens`
- **API Audit Logs**: `Settings > Technical > API Audit Logs`

## API Endpoints

- **Create Token**: `POST /api/v2/auth/token`
- **Refresh Token**: `POST /api/v2/auth/refresh`
- **Revoke Token**: `POST /api/v2/auth/revoke`
- **List Tokens**: `GET /api/v2/auth/tokens`
- **User Info**: `GET /api/v2/auth/userinfo`
- **Search Customer**: `GET /api/v2/customer/search`
- **Create Customer**: `POST /api/v2/customer/create`
- **Get Customer**: `GET /api/v2/customer/<id>`
- **Update Customer**: `PUT /api/v2/customer/<id>/update`

---

Chúc bạn thiết lập thành công! 🎉

