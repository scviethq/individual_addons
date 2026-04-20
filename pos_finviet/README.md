# Module POS FinViet

Module tích hợp cổng thanh toán FinViet cho Point of Sale trên Odoo 18.

## Cài đặt

1. Copy module vào thư mục `Individual/pos_finviet`
2. Cập nhật danh sách addons trong Odoo
3. Cài đặt module "POS FinViet"

## Cấu hình

### 1. Cấu hình Payment Method

1. Vào **Point of Sale > Configuration > Payment Methods**
2. Tạo hoặc chỉnh sửa một Payment Method
3. Chọn **Use a Payment Terminal** = **FinViet**
4. Điền các thông tin sau:
   - **FinViet Merchant ID**: Mã merchant ID từ FinViet
   - **FinViet Terminal ID**: Mã định danh thiết bị terminal
   - **FinViet API Key**: API Key từ FinViet
   - **FinViet Test Mode**: Bật/tắt chế độ test

### 2. Cấu hình POS Config

1. Vào **Point of Sale > Configuration > Point of Sale**
2. Chọn POS config cần cấu hình
3. Thêm Payment Method đã cấu hình FinViet vào danh sách Payment Methods

## Lưu ý quan trọng

### Cần cập nhật từ tài liệu FinViet

Module này được tạo dựa trên cấu trúc của các module tích hợp thanh toán khác. Bạn **CẦN** cập nhật các thông tin sau dựa trên tài liệu `finviet_document.pdf`:

1. **API Endpoints** trong file `models/pos_payment_method.py`:
   - Dòng 60-63: Cập nhật URL endpoint test và production
   - Kiểm tra các endpoint: `/payment/request`, `/payment/status`, `/payment/cancel`

2. **Cấu trúc Request/Response**:
   - Kiểm tra format của payload gửi đi và response nhận về
   - Cập nhật các trường trong phương thức `finviet_make_payment_request`, `finviet_fetch_payment_status`, `finviet_cancel_payment_request`

3. **Webhook/Notification**:
   - Nếu FinViet sử dụng webhook, cập nhật phương thức `notification` trong `controllers/main.py`
   - Thêm xác thực signature nếu FinViet yêu cầu

4. **Các trường dữ liệu**:
   - Kiểm tra các trường cần thiết trong form cấu hình (`views/pos_payment_method_views.xml`)
   - Cập nhật các trường trong model nếu cần (`models/pos_payment_method.py`)

## Cấu trúc Module

```
pos_finviet/
├── __init__.py
├── __manifest__.py
├── README.md
├── controllers/
│   ├── __init__.py
│   └── main.py          # Xử lý webhook/notification từ FinViet
├── models/
│   ├── __init__.py
│   └── pos_payment_method.py  # Model xử lý API calls
├── static/
│   └── src/
│       └── app/
│           ├── payment_finviet.js  # Frontend payment handler
│           └── pos_store.js        # Xử lý notification
└── views/
    └── pos_payment_method_views.xml  # Form cấu hình
```

## Tính năng

- ✅ Tích hợp thanh toán FinViet cho POS
- ✅ Hỗ trợ chế độ test và production
- ✅ Polling để kiểm tra trạng thái thanh toán
- ✅ Hủy giao dịch
- ✅ Xử lý webhook/notification (nếu FinViet hỗ trợ)
- ✅ Hiển thị thông tin thẻ và giao dịch

## Troubleshooting

### Lỗi kết nối API

- Kiểm tra API Key và Merchant ID đã đúng chưa
- Kiểm tra kết nối mạng
- Kiểm tra URL endpoint đã đúng chưa (test vs production)

### Thanh toán không thành công

- Kiểm tra Terminal ID đã đúng chưa
- Kiểm tra log trong Odoo để xem chi tiết lỗi
- Kiểm tra thiết bị terminal đã kết nối và sẵn sàng chưa

## Hỗ trợ

Nếu gặp vấn đề, vui lòng kiểm tra:
1. Tài liệu FinViet (`Individual/finviet_document.pdf`)
2. Log trong Odoo (Settings > Technical > Logging)
3. Console browser để xem lỗi JavaScript (nếu có)
