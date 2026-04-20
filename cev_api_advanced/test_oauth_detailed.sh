#!/bin/bash

# Script test OAuth flow chi tiết
# Sử dụng: 
#   SERVER_URL=http://localhost:8069 DB_NAME=odoo PROVIDER_NAME="Odoo API" ./test_oauth_detailed.sh

# ============================================
# CẤU HÌNH
# ============================================
SERVER_URL="${SERVER_URL:-http://localhost:8069}"
DB_NAME="${DB_NAME:-odoo}"
PROVIDER_NAME="${PROVIDER_NAME:-Odoo API}"
PROVIDER_ID="${PROVIDER_ID:-}"
REDIRECT_URI="${REDIRECT_URI:-http://localhost/callback}"
JWT_VALIDATOR_NAME="${JWT_VALIDATOR_NAME:-api_keycloak}"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

# Helper function để URL encode
urlencode() {
    echo -n "$1" | jq -sRr @uri
}

print_step() {
    echo ""
    echo -e "${CYAN}════════════════════════════════════════${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${CYAN}════════════════════════════════════════${NC}"
    echo ""
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_info() {
    echo -e "${CYAN}ℹ️  $1${NC}"
}

# ============================================
# Bước 1: Test endpoint /api/v2/auth/oauth/url
# ============================================
print_step "Bước 1: Test GET /api/v2/auth/oauth/url"

if [ -z "$PROVIDER_ID" ]; then
    TEST_URL="${SERVER_URL}/api/v2/auth/oauth/url?provider_name=$(urlencode "$PROVIDER_NAME")&redirect_uri=$(urlencode "$REDIRECT_URI")&db=${DB_NAME}"
else
    TEST_URL="${SERVER_URL}/api/v2/auth/oauth/url?provider_id=${PROVIDER_ID}&redirect_uri=$(urlencode "$REDIRECT_URI")&db=${DB_NAME}"
fi

echo "URL: $TEST_URL"
echo ""

RESPONSE=$(curl -s -w "\n%{http_code}" "$TEST_URL")
HTTP_CODE=$(echo "$RESPONSE" | tail -n1)
BODY=$(echo "$RESPONSE" | sed '$d')

echo "HTTP Status: $HTTP_CODE"
echo "Response Body:"
echo "$BODY" | jq '.' 2>/dev/null || echo "$BODY"
echo ""

if [ "$HTTP_CODE" != "200" ]; then
    print_error "Lỗi! HTTP Status: $HTTP_CODE"
    exit 1
fi

# Parse response
AUTH_URL=$(echo "$BODY" | jq -r '.auth_url' 2>/dev/null)
RESP_PROVIDER_ID=$(echo "$BODY" | jq -r '.provider_id' 2>/dev/null)
RESP_PROVIDER_NAME=$(echo "$BODY" | jq -r '.provider_name' 2>/dev/null)

if [ -z "$AUTH_URL" ] || [ "$AUTH_URL" = "null" ]; then
    print_error "Không tìm thấy auth_url trong response"
    exit 1
fi

print_success "Lấy OAuth URL thành công"
echo "  Auth URL: $AUTH_URL"
echo "  Provider ID: $RESP_PROVIDER_ID"
echo "  Provider Name: $RESP_PROVIDER_NAME"

# ============================================
# Bước 2: Test endpoint /api/v2/auth/oauth/authorize
# ============================================
print_step "Bước 2: Test GET /api/v2/auth/oauth/authorize"

if [ -z "$PROVIDER_ID" ]; then
    AUTHORIZE_URL="${SERVER_URL}/api/v2/auth/oauth/authorize?provider_name=$(urlencode "$PROVIDER_NAME")&redirect_uri=$(urlencode "$REDIRECT_URI")&db=${DB_NAME}"
else
    AUTHORIZE_URL="${SERVER_URL}/api/v2/auth/oauth/authorize?provider_id=${PROVIDER_ID}&redirect_uri=$(urlencode "$REDIRECT_URI")&db=${DB_NAME}"
fi

echo "URL: $AUTHORIZE_URL"
echo ""

# Test với curl -I để chỉ lấy headers (không follow redirect)
HEADERS=$(curl -s -I -w "\nHTTP_CODE:%{http_code}" "$AUTHORIZE_URL")
HTTP_CODE=$(echo "$HEADERS" | grep "HTTP_CODE" | cut -d: -f2)
LOCATION=$(echo "$HEADERS" | grep -i "location:" | cut -d: -f2- | tr -d '\r' | xargs)

echo "HTTP Status: $HTTP_CODE"
if [ -n "$LOCATION" ]; then
    echo "Location Header: $LOCATION"
fi
echo ""

if [ "$HTTP_CODE" = "302" ] || [ "$HTTP_CODE" = "303" ] || [ "$HTTP_CODE" = "307" ]; then
    print_success "Redirect thành công"
    echo "  Redirect đến: $LOCATION"
elif [ "$HTTP_CODE" = "200" ]; then
    # Nếu không redirect, có thể là JSON response
    FULL_RESPONSE=$(curl -s "$AUTHORIZE_URL")
    echo "Response (không redirect):"
    echo "$FULL_RESPONSE" | jq '.' 2>/dev/null || echo "$FULL_RESPONSE"
    
    # Kiểm tra có phải error không
    ERROR=$(echo "$FULL_RESPONSE" | jq -r '.error' 2>/dev/null)
    if [ -n "$ERROR" ] && [ "$ERROR" != "null" ]; then
        print_error "Lỗi: $ERROR"
        exit 1
    fi
else
    print_error "Lỗi! HTTP Status: $HTTP_CODE"
    FULL_RESPONSE=$(curl -s "$AUTHORIZE_URL")
    echo "Response:"
    echo "$FULL_RESPONSE" | jq '.' 2>/dev/null || echo "$FULL_RESPONSE"
    exit 1
fi

# ============================================
# Bước 3: Hướng dẫn test OAuth flow thủ công
# ============================================
print_step "Bước 3: Hướng dẫn test OAuth flow"

print_info "Để hoàn tất OAuth flow, bạn cần:"
echo ""
echo "1. Mở URL sau trong browser:"
echo -e "   ${YELLOW}$AUTHORIZE_URL${NC}"
echo ""
echo "2. Đăng nhập với user có quyền"
echo ""
echo "3. Sau khi authorize, bạn sẽ được redirect về với access_token trong URL hash"
echo "   Ví dụ: http://localhost/callback#access_token=YOUR_TOKEN&..."
echo ""
echo "4. Copy access_token và sử dụng để test Bước 4"

# ============================================
# Bước 4: Test endpoint /api/v2/auth/token (nếu có OAuth token)
# ============================================
if [ -n "$OAUTH_TOKEN" ]; then
    print_step "Bước 4: Test POST /api/v2/auth/token"
    
    TOKEN_URL="${SERVER_URL}/api/v2/auth/token"
    echo "URL: $TOKEN_URL"
    echo "OAuth Token: ${OAUTH_TOKEN:0:20}..."
    echo ""
    
    RESPONSE=$(curl -s -w "\n%{http_code}" -X POST "$TOKEN_URL" \
        -H "Content-Type: application/json" \
        -H "Authorization: Bearer $OAUTH_TOKEN" \
        -d "{\"validator_name\": \"$JWT_VALIDATOR_NAME\"}")
    
    HTTP_CODE=$(echo "$RESPONSE" | tail -n1)
    BODY=$(echo "$RESPONSE" | sed '$d')
    
    echo "HTTP Status: $HTTP_CODE"
    echo "Response Body:"
    echo "$BODY" | jq '.' 2>/dev/null || echo "$BODY"
    echo ""
    
    if [ "$HTTP_CODE" = "200" ]; then
        print_success "Tạo JWT token thành công"
        JWT_TOKEN=$(echo "$BODY" | jq -r '.access_token' 2>/dev/null)
        REFRESH_TOKEN=$(echo "$BODY" | jq -r '.refresh_token' 2>/dev/null)
        
        if [ -n "$JWT_TOKEN" ] && [ "$JWT_TOKEN" != "null" ]; then
            echo "  JWT Token: ${JWT_TOKEN:0:50}..."
            echo "  Refresh Token: ${REFRESH_TOKEN:0:50}..."
        fi
    else
        print_error "Lỗi! HTTP Status: $HTTP_CODE"
    fi
else
    print_step "Bước 4: Test POST /api/v2/auth/token (bỏ qua - chưa có OAUTH_TOKEN)"
    print_info "Để test bước này, set biến môi trường:"
    echo "  export OAUTH_TOKEN='your_oauth_token_here'"
    echo "  $0"
fi

# ============================================
# Tổng kết
# ============================================
echo ""
echo -e "${CYAN}════════════════════════════════════════${NC}"
echo -e "${GREEN}Test hoàn tất!${NC}"
echo -e "${CYAN}════════════════════════════════════════${NC}"
echo ""
print_info "Các endpoint đã test:"
echo "  1. GET  /api/v2/auth/oauth/url ✅"
echo "  2. GET  /api/v2/auth/oauth/authorize ✅"
if [ -n "$OAUTH_TOKEN" ]; then
    echo "  3. POST /api/v2/auth/token ✅"
else
    echo "  3. POST /api/v2/auth/token ⏭️  (chưa test)"
fi
echo ""














