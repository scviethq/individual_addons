#!/bin/bash
# Script test API JWT Authentication
# Sử dụng: ./test_api.sh <odoo-url> <public-key> <secret-key>
# Ví dụ: ./test_api.sh http://localhost:8069 your-public-key your-secret-key

ODOO_URL="${1:-http://localhost:8069}"
PUBLIC_KEY="${2:-your-public-key-here}"
SECRET_KEY="${3:-your-secret-key-here}"

echo "=========================================="
echo "Testing API JWT Authentication"
echo "=========================================="
echo "Odoo URL: $ODOO_URL"
echo "Public Key: $PUBLIC_KEY"
echo ""
echo ""

# Step 1: Lấy JWT token
echo "Step 1: Lấy JWT token từ API keys..."
echo "----------------------------------------"
RESPONSE=$(curl -s -X POST "$ODOO_URL/api/v1/auth/token" \
  -H "Content-Type: application/json" \
  -d "{
    \"public_key\": \"$PUBLIC_KEY\",
    \"secret_key\": \"$SECRET_KEY\"
  }")

echo "Response:"
echo "$RESPONSE" | python3 -m json.tool 2>/dev/null || echo "$RESPONSE"
echo ""

# Extract JWT token và refresh token từ response
JWT_TOKEN=$(echo "$RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin).get('access_token', ''))" 2>/dev/null)
REFRESH_TOKEN=$(echo "$RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin).get('refresh_token', ''))" 2>/dev/null)

if [ -z "$JWT_TOKEN" ]; then
    echo "❌ Không thể lấy JWT token. Kiểm tra lại public_key và secret_key."
    exit 1
fi

echo "✅ JWT Token nhận được: ${JWT_TOKEN:0:50}..."
if [ -n "$REFRESH_TOKEN" ]; then
    echo "✅ Refresh Token nhận được: ${REFRESH_TOKEN:0:50}..."
fi
echo ""
echo ""

# Step 2: Sử dụng JWT token để truy cập protected endpoint
echo "Step 2: Sử dụng JWT token để truy cập endpoint /api/v1/data..."
echo "----------------------------------------"
RESPONSE2=$(curl -s -X GET "$ODOO_URL/api/v1/data" \
  -H "Authorization: Bearer $JWT_TOKEN")

echo "Response:"
echo "$RESPONSE2" | python3 -m json.tool 2>/dev/null || echo "$RESPONSE2"
echo ""

# Kiểm tra response
if echo "$RESPONSE2" | grep -q "user_id"; then
    echo "✅ Thành công! Đã truy cập được endpoint với JWT token."
else
    echo "❌ Lỗi khi truy cập endpoint. Kiểm tra lại JWT token."
fi

echo ""
echo ""

# Step 3: Test refresh token (nếu có)
if [ -n "$REFRESH_TOKEN" ]; then
    echo "Step 3: Test refresh token..."
    echo "----------------------------------------"
    RESPONSE3=$(curl -s -X POST "$ODOO_URL/api/v1/auth/refresh" \
      -H "Content-Type: application/json" \
      -d "{
        \"refresh_token\": \"$REFRESH_TOKEN\"
      }")
    
    echo "Response:"
    echo "$RESPONSE3" | python3 -m json.tool 2>/dev/null || echo "$RESPONSE3"
    echo ""
    
    NEW_JWT_TOKEN=$(echo "$RESPONSE3" | python3 -c "import sys, json; print(json.load(sys.stdin).get('access_token', ''))" 2>/dev/null)
    
    if [ -n "$NEW_JWT_TOKEN" ]; then
        echo "✅ Thành công! Đã refresh được JWT token mới: ${NEW_JWT_TOKEN:0:50}..."
    else
        echo "❌ Lỗi khi refresh token."
    fi
    echo ""
    echo ""
fi

echo "=========================================="
echo "Test hoàn tất!"
echo "=========================================="
