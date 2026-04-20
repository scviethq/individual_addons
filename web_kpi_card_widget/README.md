# Web KPI Card Widget

Module Odoo 18 cung cấp widget "kpi_card" để hiển thị dữ liệu số (float, integer, monetary) dưới dạng thẻ thống kê KPI chuyên nghiệp và đẹp mắt.

## Tính năng

- ✅ Hiển thị giá trị số với định dạng phù hợp (currency, float, integer)
- ✅ Tùy chỉnh màu sắc, icon và label thông qua options
- ✅ Thiết kế responsive với Bootstrap 5
- ✅ Hiệu ứng hover đẹp mắt
- ✅ Hỗ trợ hơn 40 màu sắc đa dạng (Bootstrap colors, gradients, và multi-color gradients)

## Cài đặt

1. Copy module vào thư mục addons của Odoo:
   ```bash
   cp -r web_kpi_card_widget /path/to/odoo/addons/
   ```

2. Cập nhật danh sách apps:
   - Vào Settings > Apps > Update Apps List

3. Tìm và cài đặt module "Web KPI Card Widget"

## Sử dụng

### Cú pháp cơ bản

```xml
<field name="field_name" 
       widget="kpi_card" 
       nolabel="1" 
       options="{'label': 'Tiêu đề', 'icon': 'fa-icon-name', 'color': 'bg-primary'}"/>
```

### Các tham số trong options

- **label**: Tiêu đề hiển thị trên card (mặc định: tên field)
- **icon**: FontAwesome icon class (mặc định: 'fa-chart-line')
- **color**: Color class (mặc định: 'bg-primary')

### Các màu có sẵn

#### Màu cơ bản Bootstrap
- `bg-primary` - Xanh dương
- `bg-success` - Xanh lá
- `bg-info` - Xanh nhạt
- `bg-warning` - Vàng
- `bg-danger` - Đỏ
- `bg-secondary` - Xám
- `bg-dark` - Đen
- `bg-red` - Đỏ
- `bg-blue` - Xanh dương

#### Màu Purple & Violet
- `bg-purple` - Tím
- `bg-gradient-purple` - Gradient tím
- `bg-violet` - Tím violet
- `bg-gradient-violet` - Gradient violet
- `bg-indigo` - Chàm
- `bg-gradient-indigo` - Gradient chàm

#### Màu Pink & Rose
- `bg-pink` - Hồng
- `bg-gradient-pink` - Gradient hồng
- `bg-rose` - Hồng đào
- `bg-gradient-rose` - Gradient hồng đào

#### Màu Orange & Amber
- `bg-orange` - Cam
- `bg-gradient-orange` - Gradient cam
- `bg-amber` - Hổ phách
- `bg-gradient-amber` - Gradient hổ phách

#### Màu Teal & Cyan
- `bg-teal` - Xanh ngọc
- `bg-gradient-teal` - Gradient xanh ngọc
- `bg-cyan` - Xanh cyan
- `bg-gradient-cyan` - Gradient cyan

#### Màu Green & Emerald
- `bg-emerald` - Xanh lục bảo
- `bg-gradient-emerald` - Gradient emerald
- `bg-lime` - Xanh chanh
- `bg-gradient-lime` - Gradient lime

#### Màu Sky & Blue
- `bg-sky` - Xanh trời
- `bg-gradient-sky` - Gradient sky
- `bg-blue` - Xanh dương
- `bg-gradient-blue` - Gradient blue

#### Gradient đặc biệt (Multi-color)
- `bg-gradient-sunset` - Hoàng hôn (Cam → Hồng → Tím)
- `bg-gradient-ocean` - Đại dương (Cyan → Xanh → Chàm)
- `bg-gradient-forest` - Rừng (Emerald → Xanh lá)
- `bg-gradient-fire` - Lửa (Hổ phách → Cam → Đỏ)
- `bg-gradient-royal` - Hoàng gia (Chàm → Tím → Hồng)
- `bg-gradient-tropical` - Nhiệt đới (Xanh ngọc → Emerald → Lime)
- `bg-gradient-cosmic` - Vũ trụ (Xanh → Tím → Hồng)
- `bg-gradient-mint` - Bạc hà (Emerald → Teal → Cyan)
- `bg-gradient-gold` - Vàng (Vàng → Hổ phách → Cam)
- `bg-gradient-silver` - Bạc (Xám các sắc độ)

### Các kiểu field được hỗ trợ

- **float**: Số thập phân
- **integer**: Số nguyên
- **monetary**: Tiền tệ

### Ví dụ sử dụng

#### Ví dụ 1: Hiển thị doanh thu

```xml
<field name="credit" 
       widget="kpi_card" 
       nolabel="1"
       options="{'label': 'Doanh thu', 'icon': 'fa-line-chart', 'color': 'bg-primary'}"/>
```

#### Ví dụ 2: Hiển thị công nợ

```xml
<field name="debit" 
       widget="kpi_card" 
       nolabel="1"
       options="{'label': 'Công nợ', 'icon': 'fa-money-bill-wave', 'color': 'bg-danger'}"/>
```

#### Ví dụ 3: Hiển thị tổng tiền (monetary)

```xml
<field name="amount_total" 
       widget="kpi_card" 
       nolabel="1"
       options="{'label': 'Tổng tiền', 'icon': 'fa-dollar-sign', 'color': 'bg-success'}"/>
```

#### Ví dụ 4: Hiển thị 4 KPI cạnh nhau với màu đặc biệt

```xml
<div class="row mt-3 mb-3">
    <div class="col-12 col-md-3">
        <field name="field1" 
               widget="kpi_card" 
               nolabel="1"
               options="{'label': 'Doanh thu', 'icon': 'fa-chart-line', 'color': 'bg-gradient-sunset'}"/>
    </div>
    <div class="col-12 col-md-3">
        <field name="field2" 
               widget="kpi_card" 
               nolabel="1"
               options="{'label': 'Lợi nhuận', 'icon': 'fa-chart-bar', 'color': 'bg-gradient-ocean'}"/>
    </div>
    <div class="col-12 col-md-3">
        <field name="field3" 
               widget="kpi_card" 
               nolabel="1"
               options="{'label': 'Khách hàng', 'icon': 'fa-users', 'color': 'bg-gradient-royal'}"/>
    </div>
    <div class="col-12 col-md-3">
        <field name="field4" 
               widget="kpi_card" 
               nolabel="1"
               options="{'label': 'Đánh giá', 'icon': 'fa-star', 'color': 'bg-gradient-gold'}"/>
    </div>
</div>
```

### Layout responsive

Widget tự động responsive:
- Desktop: Sử dụng `col-md-3` để hiển thị 4 cards trên một hàng
- Mobile: Tự động chuyển sang `col-12` để hiển thị 1 card trên một hàng

## Cấu trúc module

```
web_kpi_card_widget/
├── __init__.py
├── __manifest__.py
├── README.md
├── static/
│   └── src/
│       └── components/
│           └── kpi_card/
│               ├── kpi_card.js      # Component OWL
│               ├── kpi_card.xml      # Template XML
│               └── kpi_card.scss     # Stylesheet
└── views/
    └── view_example.xml              # Ví dụ sử dụng
```

## Yêu cầu

- Odoo 18.0
- Module `web` (đã có sẵn trong Odoo)

## Tác giả

CEV

## License

LGPL-3

