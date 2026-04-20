#!/bin/bash

# Script test OAuth flow
# Sử dụng: ./test_oauth_flow.sh

# ============================================
# CẤU HÌNH - Thay đổi các giá trị sau:
# ============================================
SERVER_URL="${SERVER_URL:-http://localhost:8023}"
DB_NAME="${DB_NAME:-mrp2_02}"
PROVIDER_NAME="${PROVIDER_NAME:-Local api}"  # Hoặc dùng PROVIDER_ID
PROVIDER_ID="${PROVIDER_ID:-}"  # Nếu có, sẽ dùng thay cho PROVIDER_NAME
REDIRECT_URI="${REDIRECT_URI:-http://localhost/callback}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo "========================================="
echo "Test OAuth Flow - CEV API Advanced"
echo "========================================="
echo ""
echo "Server URL: $SERVER_URL"
echo "Database: $DB_NAME"
echo "Provider: ${PROVIDER_NAME:-ID: $PROVIDER_ID}"
echo "Redirect URI: $REDIRECT_URI"
echo ""

# ============================================
# Bước 1: Test endpoint get OAuth URL
# ============================================
echo -e "${BLUE}=== Bước 1: Lấy OAuth URL ===${NC}"
echo ""

if [ -z "$PROVIDER_ID" ]; then
    # Dùng provider name
    URL="${SERVER_URL}/api/v2/auth/oauth/url?provider_name=$(echo -n "$PROVIDER_NAME" | jq -sRr @uri)&redirect_uri=$(echo -n "$REDIRECT_URI" | jq -sRr @uri)&db=${DB_NAME}"
else
    # Dùng provider ID
    URL="${SERVER_URL}/api/v2/auth/oauth/url?provider_id=${PROVIDER_ID}&redirect_uri=$(echo -n "$REDIRECT_URI" | jq -sRr @uri)&db=${DB_NAME}"
fi

echo "Request: GET $URL"
echo ""

RESPONSE=$(curl -s -w "\nHTTP_CODE:%{http_code}" "$URL")
HTTP_CODE=$(echo "$RESPONSE" | grep "HTTP_CODE" | cut -d: -f2)
BODY=$(echo "$RESPONSE" | sed '/HTTP_CODE/d')

echo "HTTP Status: $HTTP_CODE"
echo "Response:"
echo "$BODY" | jq '.' 2>/dev/null || echo "$BODY"
echo ""

if [ "$HTTP_CODE" != "200" ]; then
    echo -e "${RED}❌ Lỗi! Không thể lấy OAuth URL${NC}"
    exit 1
fi

AUTH_URL=$(echo "$BODY" | jq -r '.auth_url' 2>/dev/null)
if [ -z "$AUTH_URL" ] || [ "$AUTH_URL" = "null" ]; then
    echo -e "${RED}❌ Không tìm thấy auth_url trong response${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Lấy OAuth URL thành công!${NC}"
echo "Auth URL: $AUTH_URL"
echo ""

# ============================================
# Bước 2: Test endpoint authorize (redirect)
# ============================================
echo -e "${BLUE}=== Bước 2: Test endpoint authorize (kiểm tra redirect) ===${NC}"
echo ""

if [ -z "$PROVIDER_ID" ]; then
    AUTHORIZE_URL="${SERVER_URL}/api/v2/auth/oauth/authorize?provider_name=$(echo -n "$PROVIDER_NAME" | jq -sRr @uri)&redirect_uri=$(echo -n "$REDIRECT_URI" | jq -sRr @uri)&db=${DB_NAME}"
else
    AUTHORIZE_URL="${SERVER_URL}/api/v2/auth/oauth/authorize?provider_id=${PROVIDER_ID}&redirect_uri=$(echo -n "$REDIRECT_URI" | jq -sRr @uri)&db=${DB_NAME}"
fi

echo "Request: GET $AUTHORIZE_URL"
echo ""

# Test redirect (theo dõi redirect)
REDIRECT_RESPONSE=$(curl -s -w "\nHTTP_CODE:%{http_code}\nLOCATION:%{redirect_url}" -L "$AUTHORIZE_URL" 2>&1)
HTTP_CODE=$(echo "$REDIRECT_RESPONSE" | grep "HTTP_CODE" | cut -d: -f2)
LOCATION=$(echo "$REDIRECT_RESPONSE" | grep "LOCATION" | cut -d: -f2-)

echo "HTTP Status: $HTTP_CODE"
if [ -n "$LOCATION" ]; then
    echo "Redirect Location: $LOCATION"
fi
echo ""

if [ "$HTTP_CODE" = "302" ] || [ "$HTTP_CODE" = "303" ] || [ "$HTTP_CODE" = "307" ]; then
    echo -e "${GREEN}✅ Redirect thành công!${NC}"
    echo ""
    echo -e "${YELLOW}⚠️  Lưu ý: Bạn cần mở URL sau trong browser để hoàn tất OAuth flow:${NC}"
    echo "$AUTHORIZE_URL"
    echo ""
    echo -e "${YELLOW}Hoặc mở auth_url từ Bước 1:${NC}"
    echo "$AUTH_URL"
else
    echo -e "${YELLOW}⚠️  Response không phải redirect. Có thể là lỗi hoặc cần xử lý khác.${NC}"
    echo ""
    echo "Response body:"
    echo "$REDIRECT_RESPONSE" | sed '/HTTP_CODE/d' | sed '/LOCATION/d'
fi

echo ""
echo "========================================="
echo -e "${GREEN}Test hoàn tất!${NC}"
echo "========================================="
echo ""
echo "Các bước tiếp theo:"
echo "1. Mở URL authorize trong browser để lấy OAuth token"
echo "2. Copy access_token từ URL callback"
echo "3. Sử dụng access_token để gọi /api/v2/auth/token để đổi thành JWT"
echo ""
