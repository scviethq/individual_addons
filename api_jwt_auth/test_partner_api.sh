#!/bin/bash
# Script test Partner CRUD API với JWT Authentication
# Sử dụng: ./test_partner_api.sh <odoo-url> <public-key> <secret-key>
# Ví dụ: ./test_partner_api.sh http://localhost:8069 your-public-key your-secret-key

ODOO_URL="${1:-http://localhost:8069}"
PUBLIC_KEY="${2:-your-public-key-here}"
SECRET_KEY="${3:-your-secret-key-here}"

echo "=========================================="
echo "Testing Partner CRUD API với JWT Auth"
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

# Extract JWT token từ response
JWT_TOKEN=$(echo "$RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin).get('access_token', ''))" 2>/dev/null)

if [ -z "$JWT_TOKEN" ]; then
    echo "❌ Không thể lấy JWT token. Kiểm tra lại public_key và secret_key."
    exit 1
fi

echo "✅ JWT Token nhận được: ${JWT_TOKEN:0:50}..."
echo ""
echo ""

# Step 2: List Partners
echo "Step 2: Lấy danh sách partners..."
echo "----------------------------------------"
RESPONSE2=$(curl -s -X GET "$ODOO_URL/api/v1/partners?limit=5" \
  -H "Authorization: Bearer $JWT_TOKEN")

echo "Response:"
echo "$RESPONSE2" | python3 -m json.tool 2>/dev/null || echo "$RESPONSE2"
echo ""

if echo "$RESPONSE2" | grep -q "data"; then
    echo "✅ Thành công! Đã lấy được danh sách partners."
else
    echo "❌ Lỗi khi lấy danh sách partners."
fi
echo ""
echo ""

# Step 3: Create Partner
echo "Step 3: Tạo partner mới..."
echo "----------------------------------------"
PARTNER_NAME="Test Partner $(date +%s)"
RESPONSE3=$(curl -s -X POST "$ODOO_URL/api/v1/partners" \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"name\": \"$PARTNER_NAME\",
    \"email\": \"test$(date +%s)@example.com\",
    \"phone\": \"123456789\",
    \"is_company\": false
  }")

echo "Response:"
echo "$RESPONSE3" | python3 -m json.tool 2>/dev/null || echo "$RESPONSE3"
echo ""

# Extract partner ID từ response
PARTNER_ID=$(echo "$RESPONSE3" | python3 -c "import sys, json; print(json.load(sys.stdin).get('id', ''))" 2>/dev/null)

if [ -n "$PARTNER_ID" ]; then
    echo "✅ Thành công! Đã tạo partner với ID: $PARTNER_ID"
else
    echo "❌ Lỗi khi tạo partner."
    exit 1
fi
echo ""
echo ""

# Step 4: Get Partner
echo "Step 4: Lấy thông tin chi tiết partner..."
echo "----------------------------------------"
RESPONSE4=$(curl -s -X GET "$ODOO_URL/api/v1/partners/$PARTNER_ID" \
  -H "Authorization: Bearer $JWT_TOKEN")

echo "Response:"
echo "$RESPONSE4" | python3 -m json.tool 2>/dev/null || echo "$RESPONSE4"
echo ""

if echo "$RESPONSE4" | grep -q "\"id\": $PARTNER_ID"; then
    echo "✅ Thành công! Đã lấy được thông tin partner."
else
    echo "❌ Lỗi khi lấy thông tin partner."
fi
echo ""
echo ""

# Step 5: Update Partner
echo "Step 5: Cập nhật partner..."
echo "----------------------------------------"
RESPONSE5=$(curl -s -X PUT "$ODOO_URL/api/v1/partners/$PARTNER_ID" \
  -H "Authorization: Bearer $JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"name\": \"Updated $PARTNER_NAME\",
    \"email\": \"updated$(date +%s)@example.com\"
  }")

echo "Response:"
echo "$RESPONSE5" | python3 -m json.tool 2>/dev/null || echo "$RESPONSE5"
echo ""

if echo "$RESPONSE5" | grep -q "updated successfully"; then
    echo "✅ Thành công! Đã cập nhật partner."
else
    echo "❌ Lỗi khi cập nhật partner."
fi
echo ""
echo ""

# Step 6: Delete Partner
echo "Step 6: Xóa partner..."
echo "----------------------------------------"
RESPONSE6=$(curl -s -X DELETE "$ODOO_URL/api/v1/partners/$PARTNER_ID" \
  -H "Authorization: Bearer $JWT_TOKEN")

echo "Response:"
echo "$RESPONSE6" | python3 -m json.tool 2>/dev/null || echo "$RESPONSE6"
echo ""

if echo "$RESPONSE6" | grep -q "deleted successfully"; then
    echo "✅ Thành công! Đã xóa partner."
else
    echo "❌ Lỗi khi xóa partner."
fi
echo ""
echo ""

echo "=========================================="
echo "Test Partner CRUD API hoàn tất!"
echo "=========================================="
