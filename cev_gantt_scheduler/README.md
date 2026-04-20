# CEV Gantt Scheduler Widget

Module Odoo 18 cung cấp widget Gantt chart để hiển thị và chỉnh sửa dữ liệu lịch trình sản xuất từ field text chứa JSON.

## Tính năng

- **Hiển thị Gantt Chart**: Hiển thị các task theo timeline với khả năng nhóm theo resource
- **Kéo thả**: Có thể kéo thả các task để thay đổi thời gian bắt đầu/kết thúc
- **Dependencies**: Hiển thị và quản lý dependencies giữa các task
- **Zoom & Pan**: Phóng to/thu nhỏ và cuộn timeline
- **Responsive**: Giao diện thích ứng với các kích thước màn hình khác nhau

## Cách sử dụng

### 1. Cài đặt module

```bash
# Copy module vào thư mục addons
cp -r cev_gantt_scheduler /path/to/odoo/addons/

# Cập nhật danh sách module
# Trong Odoo: Apps > Update Apps List
```

### 2. Sử dụng widget trong form view

```xml
<field name="schedule_data" widget="gantt_scheduler"/>
```

### 3. Định dạng dữ liệu JSON

Widget mong đợi dữ liệu JSON với cấu trúc sau:

```json
{
  "tasks": [
    {
      "job_id": "WO1",
      "name": "WO1_op1_1",
      "task_id": "op1_1",
      "resource": "R-MX02",
      "start": 360,
      "end": 420,
      "quantity_on_res": 100
    }
  ],
  "makespan": 514,
  "total_cost": 514,
  "dependencies": [
    {
      "task_id": "op1_2",
      "depends_on_task_id": "op1_1",
      "dependency_type": "finish_to_start",
      "lag_time": 0
    }
  ]
}
```

### 4. Các trường dữ liệu

#### Tasks
- `job_id`: ID của job/work order
- `name`: Tên hiển thị của task
- `task_id`: ID duy nhất của task
- `resource`: Tên resource/máy móc
- `start`: Thời gian bắt đầu (phút)
- `end`: Thời gian kết thúc (phút)
- `quantity_on_res`: Số lượng trên resource

#### Dependencies
- `task_id`: ID task phụ thuộc
- `depends_on_task_id`: ID task được phụ thuộc
- `dependency_type`: Loại dependency (finish_to_start, start_to_start, etc.)
- `lag_time`: Thời gian lag (phút)

## Demo

Module bao gồm demo model `cev.gantt.demo` để test widget:

1. Vào menu **Tools > Gantt Demo**
2. Tạo record mới hoặc sử dụng dữ liệu mẫu
3. Chuyển sang tab "Gantt Schedule" để xem widget

## Tùy chỉnh

### Thay đổi màu sắc

Chỉnh sửa file `static/src/css/gantt_widget.css`:

```css
.o_gantt_scheduler_widget {
    border: 1px solid #your-color;
    background: #your-background;
}
```

### Thay đổi kích thước canvas

Trong template XML:

```xml
<canvas t-ref="canvas" 
        class="o_gantt_scheduler_canvas"
        width="1200" 
        height="400">
</canvas>
```

## API

### JavaScript Methods

- `parseData()`: Parse dữ liệu JSON từ field
- `render()`: Vẽ lại Gantt chart
- `updateFieldValue()`: Cập nhật giá trị field
- `toggleGroupByResource()`: Bật/tắt nhóm theo resource
- `changeTimeScale(scale)`: Thay đổi thang thời gian

### Events

- `mousedown`: Bắt đầu kéo task
- `mousemove`: Kéo task
- `mouseup`: Kết thúc kéo task
- `wheel`: Zoom in/out

## Troubleshooting

### Widget không hiển thị
- Kiểm tra dữ liệu JSON có đúng format không
- Kiểm tra console browser có lỗi JavaScript không
- Đảm bảo module đã được cài đặt và restart Odoo

### Kéo thả không hoạt động
- Kiểm tra canvas có được render đúng không
- Kiểm tra event listeners có được attach không

### Dependencies không hiển thị
- Kiểm tra dữ liệu dependencies có đúng format không
- Kiểm tra task_id có match với tasks không

## License

LGPL-3
