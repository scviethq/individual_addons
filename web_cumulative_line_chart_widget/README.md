# Web Cumulative Line Chart Widget

Module Odoo 18 cung cấp widget "cumulative_line_chart" để hiển thị biểu đồ đường tích lũy theo dõi tiến độ lập lịch sản xuất.

## Tính năng

- ✅ Hiển thị 2 đường tích lũy: `order_qty` và `scheduled_qty`
- ✅ Dữ liệu được gom theo ngày (date)
- ✅ Tất cả `product_id` được cộng gộp chung (không chia theo từng sản phẩm)
- ✅ Tự động cập nhật khi record thay đổi (reload / onchange)
- ✅ Sử dụng Chart.js (thư viện chart tiêu chuẩn của Odoo)
- ✅ Tính cumulative được thực hiện ở frontend
- ✅ Hỗ trợ cả JSON field và one2many field

## Cài đặt

1. Copy module vào thư mục addons của Odoo:
   ```bash
   cp -r web_cumulative_line_chart_widget /path/to/odoo/addons/
   ```

2. Cập nhật danh sách apps:
   - Vào Settings > Apps > Update Apps List

3. Tìm và cài đặt module "Web Cumulative Line Chart Widget"

## Cấu trúc dữ liệu

Widget yêu cầu dữ liệu đầu vào có cấu trúc như sau:

```json
[
    {
        "date": "2024-01-01",
        "order_qty": 100,
        "scheduled_qty": 80
    },
    {
        "date": "2024-01-02",
        "order_qty": 150,
        "scheduled_qty": 120
    },
    ...
]
```

### Giải thích các trường:

- **date**: Ngày (format: YYYY-MM-DD)
- **order_qty**: Số lượng yêu cầu sản xuất
- **scheduled_qty**: Số lượng đã được lập lịch

## Sử dụng

### Cách 1: Sử dụng với JSON field (Text field)

```xml
<field name="chart_data_json" 
       widget="cumulative_line_chart"
       nolabel="1"/>
```

Dữ liệu trong field `chart_data_json` phải là chuỗi JSON hợp lệ.

### Cách 2: Sử dụng với One2many field

```xml
<field name="chart_data_lines" 
       widget="cumulative_line_chart"
       nolabel="1"/>
```

Model của one2many field phải có các trường:
- `date` (Date field)
- `order_qty` (Float field)
- `scheduled_qty` (Float field)

### Ví dụ đầy đủ trong Form View

```xml
<form string="Lập lịch sản xuất">
    <sheet>
        <group>
            <field name="name"/>
        </group>
        
        <group string="Biểu đồ tiến độ tích lũy">
            <field name="chart_data_json" 
                   widget="cumulative_line_chart"
                   nolabel="1"/>
        </group>
        
        <group string="Dữ liệu chi tiết">
            <field name="chart_data_lines" nolabel="1">
                <list>
                    <field name="date"/>
                    <field name="product_id"/>
                    <field name="order_qty"/>
                    <field name="scheduled_qty"/>
                </list>
            </field>
        </group>
    </sheet>
</form>
```

## Cách hoạt động

1. **Thu thập dữ liệu**: Widget lấy dữ liệu từ field (JSON hoặc one2many)

2. **Gom nhóm theo ngày**: Tất cả các bản ghi có cùng ngày được gom lại và tính tổng:
   - Tổng `order_qty` cho mỗi ngày
   - Tổng `scheduled_qty` cho mỗi ngày
   - Tất cả `product_id` được cộng gộp chung

3. **Sắp xếp theo ngày**: Dữ liệu được sắp xếp theo `date` tăng dần

4. **Tính tích lũy**: Tính giá trị tích lũy:
   - `cumulative_order_qty` = tổng `order_qty` từ ngày đầu tiên đến ngày hiện tại
   - `cumulative_scheduled_qty` = tổng `scheduled_qty` từ ngày đầu tiên đến ngày hiện tại

5. **Vẽ biểu đồ**: Sử dụng Chart.js để vẽ 2 đường:
   - Đường xanh: Số lượng yêu cầu tích lũy
   - Đường đỏ: Số lượng đã lập lịch tích lũy

## Ví dụ dữ liệu mẫu

```json
[
    {"date": "2024-01-01", "order_qty": 100, "scheduled_qty": 80},
    {"date": "2024-01-02", "order_qty": 150, "scheduled_qty": 120},
    {"date": "2024-01-03", "order_qty": 200, "scheduled_qty": 180},
    {"date": "2024-01-04", "order_qty": 120, "scheduled_qty": 100},
    {"date": "2024-01-05", "order_qty": 180, "scheduled_qty": 160}
]
```

Kết quả tích lũy:
- 2024-01-01: order_qty = 100, scheduled_qty = 80
- 2024-01-02: order_qty = 250 (100+150), scheduled_qty = 200 (80+120)
- 2024-01-03: order_qty = 450 (250+200), scheduled_qty = 380 (200+180)
- ...

## Tùy chỉnh

### Thay đổi màu sắc đường biểu đồ

Mở file `cumulative_line_chart.js` và chỉnh sửa trong hàm `renderChart()`:

```javascript
datasets: [
    {
        label: 'Số lượng yêu cầu tích lũy',
        borderColor: 'rgb(75, 192, 192)',  // Màu đường
        backgroundColor: 'rgba(75, 192, 192, 0.2)',  // Màu nền
        ...
    },
    {
        label: 'Số lượng đã lập lịch tích lũy',
        borderColor: 'rgb(255, 99, 132)',  // Màu đường
        backgroundColor: 'rgba(255, 99, 132, 0.2)',  // Màu nền
        ...
    }
]
```

### Thay đổi chiều cao biểu đồ

Chỉnh sửa file `cumulative_line_chart.scss`:

```scss
.o_cumulative_line_chart_container {
    height: 500px;  // Thay đổi chiều cao ở đây
    min-height: 500px;
}
```

## Cấu trúc module

```
web_cumulative_line_chart_widget/
├── __init__.py
├── __manifest__.py
├── README.md
├── models/
│   ├── __init__.py
│   └── demo_model.py          # Model demo để test
├── static/
│   └── src/
│       └── components/
│           └── cumulative_line_chart/
│               ├── cumulative_line_chart.js      # Component OWL
│               ├── cumulative_line_chart.xml     # Template XML
│               └── cumulative_line_chart.scss     # Stylesheet
└── views/
    └── demo_views.xml          # Views demo
```

## Yêu cầu

- Odoo 18.0
- Module `web` (đã có sẵn trong Odoo)
- Chart.js (đã được load tự động trong Odoo)

## Lưu ý kỹ thuật

1. **Tính cumulative ở frontend**: Tất cả việc tính toán tích lũy được thực hiện ở frontend để giảm tải cho server.

2. **Tự động cập nhật**: Widget tự động cập nhật khi:
   - Record được reload
   - Field value thay đổi (onchange)
   - One2many field được thêm/xóa/sửa

3. **Hỗ trợ nhiều loại field**:
   - JSON field (Text field chứa JSON)
   - One2many field
   - Many2many field

4. **Xử lý lỗi**: Widget sẽ hiển thị thông báo nếu:
   - Không có dữ liệu
   - Dữ liệu JSON không hợp lệ
   - Chart.js không được tải

## Demo

Module bao gồm model demo (`cumulative.chart.demo`) để test widget. Sau khi cài đặt module, bạn có thể:

1. Vào menu: **Demo Cumulative Chart**
2. Tạo bản ghi mới
3. Nhập dữ liệu JSON hoặc thêm dòng trong one2many field
4. Xem biểu đồ tự động cập nhật

## Tác giả

CEV

## License

LGPL-3

