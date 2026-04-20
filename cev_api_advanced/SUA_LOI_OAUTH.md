# Sửa lỗi OAuth: KeyError 'state'

## Vấn đề

Khi truy cập trực tiếp OAuth URL mà không có `state` parameter, bạn sẽ gặp lỗi:
```
KeyError: 'state'
```

## Nguyên nhân

OAuth flow của Odoo yêu cầu parameter `state` chứa thông tin về:
- Database name
- Provider ID  
- Redirect URI

Parameter này phải được tạo đúng cách, không thể tự tạo thủ công.

## Giải pháp

Module đã được cập nhật với **Helper Endpoints** để tự động tạo `state` parameter đúng cách.

### Cách 1: Sử dụng Helper Endpoint (Khuyến nghị)

Thay vì truy cập trực tiếp `/auth_oauth/signin`, sử dụng helper endpoint:

```
http://your-odoo-server.com/api/v2/auth/oauth/authorize?provider_name=Odoo%20API%20Provider&redirect_uri=http://localhost/callback&db=your_db
```

Helper endpoint sẽ:
1. Tự động tạo `state` parameter đúng cách
2. Tạo OAuth URL với tất cả parameters cần thiết
3. Redirect bạn đến OAuth provider

### Cách 2: Lấy OAuth URL trước

Nếu bạn muốn lấy URL để sử dụng sau:

```bash
curl "http://your-odoo-server.com/api/v2/auth/oauth/url?provider_name=Odoo%20API%20Provider&db=your_db"
```

Response:
```json
{
  "auth_url": "http://your-odoo-server.com/auth_oauth/signin?response_type=token&client_id=...&state=...",
  "provider_id": 1,
  "provider_name": "Odoo API Provider"
}
```

Copy `auth_url` và mở trong browser.

## Cập nhật Module

Nếu bạn đã cài đặt module trước khi có helper endpoints, cần:

1. **Restart Odoo server** để load controller mới
2. **Update module** (nếu cần):
   - Settings > Apps
   - Tìm "CEV API Advanced"
   - Click "Upgrade"

## Test lại

Sau khi cập nhật, test lại với helper endpoint:

```bash
# Lấy OAuth URL
curl "http://your-odoo-server.com/api/v2/auth/oauth/url?provider_name=Odoo%20API%20Provider&db=your_db"

# Hoặc truy cập trực tiếp trong browser
http://your-odoo-server.com/api/v2/auth/oauth/authorize?provider_name=Odoo%20API%20Provider&db=your_db
```

## Lưu ý

- Thay `your_db` bằng tên database thực tế của bạn
- Nếu đã đăng nhập vào Odoo, có thể bỏ qua parameter `db`
- `provider_name` phải khớp chính xác với tên trong OAuth Provider (case-sensitive)

## Vẫn gặp lỗi?

1. Kiểm tra module đã được cập nhật chưa
2. Kiểm tra Odoo server đã restart chưa
3. Kiểm tra OAuth Provider đã được tạo và enabled chưa
4. Xem log Odoo để biết lỗi chi tiết

