# Web Cumulative Line Chart Action

Module Odoo 18 cung cấp một **Client Action generic** để hiển thị biểu đồ đường tích lũy (Cumulative Line Chart) có thể tái sử dụng cho nhiều model khác nhau.

## Tính năng

- ✅ **Generic**: Không phụ thuộc vào model cụ thể, có thể sử dụng cho bất kỳ model nào
- ✅ **Mapping linh hoạt**: Tất cả field được mapping thông qua context của action
- ✅ **Multi-group**: Hiển thị một cumulative line chart cho mỗi group (dimension value)
- ✅ **Backend RPC generic**: Python controller với method generic để lấy dữ liệu
- ✅ **Frontend OWL**: Component OWL hiện đại, không dùng JS legacy
- ✅ **Chart.js**: Sử dụng Chart.js (thư viện chart tiêu chuẩn của Odoo)
- ✅ **Tính cumulative**: Tính toán tích lũy được thực hiện ở frontend

## Cài đặt

1. Copy module vào thư mục addons của Odoo:
   ```bash
   cp -r web_cumulative_line_chart /path/to/odoo/addons/
   ```

2. Cập nhật danh sách apps:
   - Vào Settings > Apps > Update Apps List

3. Tìm và cài đặt module "Web Cumulative Line Chart"

## Cấu trúc dữ liệu

### Input (từ backend)

Backend RPC method trả về dữ liệu chuẩn hóa:

```json
{
    "data": [
        {
            "group_id": 1,
            "group_label": "Product A",
            "date": "2024-01-01",
            "demand_qty": 100.0,
            "planned_qty": 80.0
        },
        {
            "group_id": 1,
            "group_label": "Product A",
            "date": "2024-01-02",
            "demand_qty": 150.0,
            "planned_qty": 120.0
        },
        {
            "group_id": 2,
            "group_label": "Product B",
            "date": "2024-01-01",
            "demand_qty": 200.0,
            "planned_qty": 180.0
        }
    ]
}
```

### Output (biểu đồ)

Mỗi `group_id` sẽ có một biểu đồ riêng hiển thị:
- Đường xanh: Yêu cầu tích lũy (cumulative demand_qty)
- Đường đỏ: Đã lập lịch tích lũy (cumulative planned_qty)

## Sử dụng

### Cách 1: Sử dụng action có sẵn

Module cung cấp một số action mẫu:

```xml
<!-- Ví dụ với mrp.production -->
<menuitem name="Production Chart"
          action="action_cumulative_line_chart_mrp_production"/>
```

### Cách 2: Tạo action mới với mapping tùy chỉnh

Tạo một `ir.actions.client` record với mapping trong context:

```xml
<record id="action_my_custom_chart" model="ir.actions.client">
    <field name="name">My Custom Cumulative Chart</field>
    <field name="tag">cumulative_line_chart_action</field>
    <field name="target">current</field>
    <field name="context" eval="{
        'model': 'your.model.name',
        'domain': [('state', '=', 'confirmed')],
        'mapping': {
            'date_field': 'date_field_name',
            'group_field': 'group_field_name',
            'group_label_field': 'group_field_name.name',
            'demand_field': 'demand_field_name',
            'planned_field': 'planned_field_name'
        }
    }"/>
</record>
```

### Các tham số mapping

#### Bắt buộc:

- **`model`**: Tên model cần query (string)
  - Ví dụ: `'mrp.production'`, `'planning.slot'`

- **`date_field`**: Tên field chứa ngày tháng (string)
  - Ví dụ: `'date_planned_start'`, `'start_datetime'`
  - Field phải là Date hoặc Datetime

- **`group_field`**: Tên field dùng để nhóm dữ liệu (string)
  - Ví dụ: `'product_id'`, `'resource_id'`, `'workcenter_id'`
  - Field có thể là Many2one, Integer, hoặc Char

- **`demand_field`**: Tên field chứa số lượng yêu cầu (string)
  - Ví dụ: `'product_qty'`, `'demand_qty'`
  - Field phải là Float hoặc Integer

- **`planned_field`**: Tên field chứa số lượng đã lập lịch (string)
  - Ví dụ: `'qty_produced'`, `'planned_qty'`
  - Field phải là Float hoặc Integer

#### Tùy chọn:

- **`domain`**: Domain filter để lọc dữ liệu (list, mặc định: `[]`)
  - Ví dụ: `[('state', '=', 'confirmed')]`

- **`group_label_field`**: Field để lấy label hiển thị cho group (string, tùy chọn)
  - Nếu không cung cấp, sẽ sử dụng `group_field` hoặc `group_id`
  - Ví dụ: `'product_id.name'` (cho Many2one field)
  - Ví dụ: `'resource_id.name'`

## Ví dụ chi tiết

### Ví dụ 1: Biểu đồ lập lịch sản xuất (mrp.production)

```xml
<record id="action_production_cumulative_chart" model="ir.actions.client">
    <field name="name">Production Schedule - Cumulative Chart</field>
    <field name="tag">cumulative_line_chart_action</field>
    <field name="target">current</field>
    <field name="context" eval="{
        'model': 'mrp.production',
        'domain': [
            ('state', 'in', ['confirmed', 'progress']),
            ('date_planned_start', '>=', (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d'))
        ],
        'mapping': {
            'date_field': 'date_planned_start',
            'group_field': 'product_id',
            'group_label_field': 'product_id.name',
            'demand_field': 'product_qty',
            'planned_field': 'qty_produced'
        }
    }"/>
</record>
```

**Giải thích:**
- Model: `mrp.production` - Lệnh sản xuất
- Domain: Lọc các lệnh sản xuất đã xác nhận hoặc đang tiến hành trong 30 ngày gần nhất
- Date field: `date_planned_start` - Ngày bắt đầu dự kiến
- Group field: `product_id` - Nhóm theo sản phẩm
- Group label: `product_id.name` - Hiển thị tên sản phẩm
- Demand field: `product_qty` - Số lượng yêu cầu sản xuất
- Planned field: `qty_produced` - Số lượng đã sản xuất

### Ví dụ 2: Biểu đồ phân bổ nguồn lực (planning.slot)

```xml
<record id="action_planning_cumulative_chart" model="ir.actions.client">
    <field name="name">Resource Planning - Cumulative Chart</field>
    <field name="tag">cumulative_line_chart_action</field>
    <field name="target">current</field>
    <field name="context" eval="{
        'model': 'planning.slot',
        'domain': [
            ('start_datetime', '>=', (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d %H:%M:%S'))
        ],
        'mapping': {
            'date_field': 'start_datetime',
            'group_field': 'resource_id',
            'group_label_field': 'resource_id.name',
            'demand_field': 'allocated_hours',
            'planned_field': 'allocated_hours'
        }
    }"/>
</record>
```

**Giải thích:**
- Model: `planning.slot` - Slot lập lịch
- Domain: Lọc các slot trong 7 ngày gần nhất
- Date field: `start_datetime` - Thời gian bắt đầu (Datetime)
- Group field: `resource_id` - Nhóm theo nguồn lực
- Group label: `resource_id.name` - Hiển thị tên nguồn lực
- Demand field: `allocated_hours` - Số giờ được phân bổ
- Planned field: `allocated_hours` - Số giờ đã được lập lịch (cùng field)

### Ví dụ 3: Biểu đồ theo khu vực sản xuất

```xml
<record id="action_area_cumulative_chart" model="ir.actions.client">
    <field name="name">Production Area - Cumulative Chart</field>
    <field name="tag">cumulative_line_chart_action</field>
    <field name="target">current</field>
    <field name="context" eval="{
        'model': 'mrp.production',
        'domain': [('state', '!=', 'cancel')],
        'mapping': {
            'date_field': 'date_planned_start',
            'group_field': 'mrp_area_id',
            'group_label_field': 'mrp_area_id.name',
            'demand_field': 'product_qty',
            'planned_field': 'qty_produced'
        }
    }"/>
</record>
```

## Cách hoạt động

### Backend (Python Controller)

1. **Nhận request**: Controller nhận model, domain, và mapping từ frontend
2. **Query data**: Sử dụng `search_read` để lấy dữ liệu từ model
3. **Normalize data**: Chuẩn hóa dữ liệu về format:
   ```python
   {
       'group_id': int,
       'group_label': str,
       'date': str,  # YYYY-MM-DD
       'demand_qty': float,
       'planned_qty': float
   }
   ```
4. **Return**: Trả về list các dictionary chuẩn hóa

### Frontend (OWL Component)

1. **Load data**: Gọi RPC method để lấy dữ liệu từ backend
2. **Process data**: 
   - Group dữ liệu theo `group_id`
   - Sort theo `date` trong mỗi group
   - Tính cumulative cho `demand_qty` và `planned_qty`
3. **Render charts**: 
   - Tạo một chart cho mỗi group
   - Sử dụng Chart.js để render biểu đồ đường
   - Mỗi chart hiển thị 2 đường: demand (xanh) và planned (đỏ)

## Tùy chỉnh

### Thay đổi màu sắc đường biểu đồ

Mở file `cumulative_line_chart_action.js` và chỉnh sửa trong hàm `renderChart()`:

```javascript
datasets: [
    {
        label: 'Yêu cầu tích lũy',
        borderColor: 'rgb(75, 192, 192)',  // Màu đường xanh
        backgroundColor: 'rgba(75, 192, 192, 0.2)',  // Màu nền
        ...
    },
    {
        label: 'Đã lập lịch tích lũy',
        borderColor: 'rgb(255, 99, 132)',  // Màu đường đỏ
        backgroundColor: 'rgba(255, 99, 132, 0.2)',  // Màu nền
        ...
    }
]
```

### Thay đổi chiều cao biểu đồ

Chỉnh sửa file `cumulative_line_chart_action.scss`:

```scss
.o_cumulative_line_chart_wrapper {
    height: 500px;  // Thay đổi chiều cao ở đây
    min-height: 500px;
}
```

### Thay đổi label hiển thị

Chỉnh sửa trong hàm `renderChart()`:

```javascript
title: {
    display: true,
    text: groupData.group_label || `Group ${groupId}`  // Customize label
}
```

## Cấu trúc module

```
web_cumulative_line_chart/
├── __init__.py
├── __manifest__.py
├── README.md
├── controllers/
│   ├── __init__.py
│   └── cumulative_line_chart_controller.py    # RPC method generic
├── static/
│   └── src/
│       └── components/
│           └── cumulative_line_chart_action/
│               ├── cumulative_line_chart_action.js      # OWL Component
│               ├── cumulative_line_chart_action.xml      # Template XML
│               └── cumulative_line_chart_action.scss     # Stylesheet
└── views/
    └── cumulative_line_chart_views.xml  # ir.actions.client examples
```

## Yêu cầu

- Odoo 18.0
- Module `web` (đã có sẵn trong Odoo)
- Chart.js (đã được load tự động trong Odoo)

## Lưu ý kỹ thuật

### Thiết kế Generic

Module được thiết kế hoàn toàn generic:
- **Không hard-code model**: Model được truyền qua context
- **Không hard-code field**: Tất cả field được mapping qua context
- **RPC method generic**: Controller xử lý bất kỳ model nào
- **OWL component reusable**: Component có thể tái sử dụng cho nhiều use case

### Xử lý Many2one fields

Khi `group_field` là Many2one:
- Backend tự động lấy ID và name từ Many2one field
- Nếu có `group_label_field` dạng `'field_id.name'`, sẽ đọc từ related record

### Tính cumulative

Tính toán cumulative được thực hiện ở frontend:
- Giảm tải cho server
- Cho phép tương tác real-time với dữ liệu
- Dễ dàng thêm các tính toán khác (moving average, forecast, etc.)

### Performance

- **Lazy loading**: Chỉ load data khi component được mount
- **Efficient rendering**: Chỉ render charts khi data sẵn sàng
- **Memory management**: Tự động destroy charts khi component unmount

## Troubleshooting

### Chart không hiển thị

1. Kiểm tra console browser để xem có lỗi không
2. Kiểm tra Chart.js đã được load chưa: `window.Chart`
3. Kiểm tra mapping context có đúng không
4. Kiểm tra domain có trả về dữ liệu không

### Dữ liệu không đúng

1. Kiểm tra field names trong mapping có đúng không
2. Kiểm tra domain filter có hợp lệ không
3. Kiểm tra data type của các field (date, float, etc.)

### Lỗi RPC

1. Kiểm tra model name có đúng không
2. Kiểm tra user có quyền đọc model không
3. Kiểm tra log server để xem chi tiết lỗi

## Tác giả

CEV

## License

LGPL-3

