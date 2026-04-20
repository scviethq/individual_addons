# Forecast FastAPI

Module Odoo 18 cung cấp API forecast bằng FastAPI.

## Cài đặt phụ thuộc

```bash
pip install fastapi uvicorn
```

Có thể đặt biến môi trường để tùy chỉnh máy chủ:

- `FORECAST_FASTAPI_HOST` (mặc định `0.0.0.0`)
- `FORECAST_FASTAPI_PORT` (mặc định `8099`)
- `FORECAST_FASTAPI_LOG_LEVEL` (mặc định `info`)

## Sử dụng

Sau khi khởi động Odoo với module này, FastAPI phục vụ tại `http://<host>:<port>`.

### `GET /health`

Trả về trạng thái server.

### `POST /forecast`

Thân yêu cầu:

```json
{
  "product_ids": [1, 2],
  "warehouse_ids": [1],
  "start_date": "2024-01-01",
  "end_date": "2024-01-31"
}
```

Phản hồi:

```json
[
  {
    "product_id": 1,
    "warehouse_id": 1,
    "forecast_date": "2024-01-15",
    "forecast_qty": 10.0
  }
]
```

