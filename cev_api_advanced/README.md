# CEV API Advanced - Advanced Authentication & Security

Module này nâng cấp từ JWT đơn giản lên giải pháp authentication và security nâng cao với nhiều tính năng enterprise-grade.

## Tính năng nâng cấp

### 1. Refresh Token Mechanism
- Tạo refresh token khi tạo access token
- Renew access token mà không cần đăng nhập lại
- Token rotation tự động (tùy chọn)

### 2. API Key Authentication
- Hỗ trợ API Key như một phương thức authentication thay thế
- Có thể dùng cùng lúc với JWT (multi-authentication)

### 3. Rate Limiting
- Giới hạn số lượng requests per user/IP
- Configurable per user hoặc global
- Tự động block khi vượt quá limit

### 4. Audit Logging
- Log tất cả API calls với thông tin chi tiết
- Track request/response, errors, timing
- Detect suspicious activity
- Retention policy configurable

### 5. Token Management
- Quản lý tất cả tokens của user
- Revoke tokens individually hoặc tất cả
- IP whitelisting per token
- Token rotation tracking

### 6. Security Features
- IP whitelisting
- Request signing (có thể mở rộng)
- Suspicious activity detection
- Automatic token cleanup

## Cài đặt

### 1. Dependencies

```bash
# Cài đặt các module cần thiết
- base_rest
- base_rest_auth_jwt
- base_rest_auth_api_key
- auth_jwt
- auth_api_key
```

### 2. Cấu hình

1. **JWT Validator**: Tạo JWT validator như module cơ bản
2. **API Keys**: Tạo API keys trong Settings > Technical > API Keys
3. **System Parameters**: Cấu hình rate limits và các settings khác

## Sử dụng API

### Base URL

```
http://your-odoo-server.com/api/v2/
```

### 1. Tạo Token (với Refresh Token)

**POST** `/api/v2/auth/token`

**Request:**
```json
{
  "validator_name": "api_keycloak",
  "expires_in": 3600,
  "refresh_expires_in": 2592000
}
```

**Response:**
```json
{
  "access_token": "jwt_token_here",
  "refresh_token": "refresh_token_here",
  "token_type": "Bearer",
  "expires_in": 3600,
  "refresh_expires_in": 2592000
}
```

### 2. Refresh Token

**POST** `/api/v2/auth/refresh`

**Request:**
```json
{
  "refresh_token": "refresh_token_here",
  "expires_in": 3600
}
```

**Response:**
```json
{
  "access_token": "new_jwt_token",
  "refresh_token": "new_refresh_token",  // Nếu rotate token enabled
  "token_type": "Bearer",
  "expires_in": 3600
}
```

### 3. Revoke Token

**POST** `/api/v2/auth/revoke`

**Request:**
```json
{
  "refresh_token": "refresh_token_here"  // Optional
  // Hoặc "token_id": 123
  // Hoặc không có gì để revoke tất cả
}
```

### 4. List Tokens

**GET** `/api/v2/auth/tokens`

**Response:**
```json
{
  "tokens": [
    {
      "id": 1,
      "name": "Token for User Name",
      "created_at": "2024-01-01T00:00:00",
      "expires_at": "2024-01-01T01:00:00",
      "last_used_at": "2024-01-01T00:30:00",
      "ip_address": "192.168.1.1",
      "is_revoked": false
    }
  ]
}
```

### 5. Customer API (với Rate Limiting)

**GET** `/api/v2/customer/search?name=John`

**Headers:**
```
Authorization: Bearer <jwt_token>
# Hoặc
X-API-Key: <api_key>
```

## Authentication Methods

### JWT Authentication

```bash
curl -X GET "http://your-odoo-server.com/api/v2/customer/search" \
  -H "Authorization: Bearer <jwt_token>"
```

### API Key Authentication

```bash
curl -X GET "http://your-odoo-server.com/api/v2/customer/search" \
  -H "X-API-Key: <api_key>"
```

## Configuration

### System Parameters

- `api.advanced.rate_limit_per_minute`: Rate limit per minute (default: 100)
- `api.advanced.rate_limit_per_hour`: Rate limit per hour (default: 1000)
- `api.advanced.rotate_token_on_refresh`: Rotate token on refresh (default: False)
- `api.advanced.audit_log_retention_days`: Audit log retention (default: 90)

### User Settings

Mỗi user có thể cấu hình:
- `api_rate_limit_per_minute`: Rate limit riêng cho user
- `api_rate_limit_per_hour`: Rate limit riêng cho user
- `api_ip_whitelist`: Danh sách IP được phép

## Security Best Practices

### 1. Token Rotation

Enable token rotation để tăng security:

```python
# System parameter
api.advanced.rotate_token_on_refresh = True
```

### 2. IP Whitelisting

Set IP whitelist cho tokens quan trọng:

```python
token.allowed_ips = "192.168.1.1, 10.0.0.1"
```

### 3. Rate Limiting

Configure rate limits phù hợp với use case:

```python
# Global
api.advanced.rate_limit_per_minute = 100

# Per user
user.api_rate_limit_per_minute = 200
```

### 4. Audit Logging

Monitor audit logs để detect suspicious activity:

```python
# View logs
audit_logs = env['api.audit.log'].search([
    ('is_suspicious', '=', True),
    ('timestamp', '>=', last_24_hours)
])
```

## Cron Jobs

### Cleanup Expired Tokens

Tạo cron job để cleanup expired tokens:

```xml
<record id="cron_cleanup_expired_tokens" model="ir.cron">
    <field name="name">Cleanup Expired API Tokens</field>
    <field name="model_id" ref="model_api_token"/>
    <field name="state">code</field>
    <field name="code">model.cleanup_expired_tokens()</field>
    <field name="interval_number">1</field>
    <field name="interval_type">days</field>
</record>
```

### Cleanup Old Audit Logs

```xml
<record id="cron_cleanup_audit_logs" model="ir.cron">
    <field name="name">Cleanup Old Audit Logs</field>
    <field name="model_id" ref="model_api_audit_log"/>
    <field name="state">code</field>
    <field name="code">model.cleanup_old_logs(days=90)</field>
    <field name="interval_number">1</field>
    <field name="interval_type">days</field>
</record>
```

## So sánh với Module Cơ bản

| Tính năng | Module Cơ bản | Module Advanced |
|-----------|---------------|-----------------|
| JWT Authentication | ✅ | ✅ |
| Refresh Token | ❌ | ✅ |
| API Key Auth | ❌ | ✅ |
| Rate Limiting | ❌ | ✅ |
| Audit Logging | ❌ | ✅ |
| Token Management | ❌ | ✅ |
| IP Whitelisting | ❌ | ✅ |
| Token Rotation | ❌ | ✅ |
| Multi-auth Support | ❌ | ✅ |

## Migration từ Module Cơ bản

1. Cài đặt module `cev_api_advanced`
2. Update code để sử dụng `/api/v2/` thay vì `/api/v1/`
3. Implement refresh token flow trong client application
4. Configure rate limits và audit logging
5. Test thoroughly trước khi deploy production

## Troubleshooting

### Rate Limit Exceeded

- Check rate limit configuration
- Review audit logs để xem request patterns
- Adjust limits nếu cần

### Token Not Found

- Check token đã bị revoke chưa
- Verify refresh token expiration
- Check IP whitelist nếu có

### Audit Logs Too Large

- Enable cleanup cron job
- Adjust retention period
- Consider archiving old logs

## Tài liệu tham khảo

- [OAuth2 RFC 6749](https://tools.ietf.org/html/rfc6749)
- [JWT Best Practices](https://tools.ietf.org/html/rfc8725)
- [Rate Limiting Strategies](https://cloud.google.com/architecture/rate-limiting-strategies-techniques)

