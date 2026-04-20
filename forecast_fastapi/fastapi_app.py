from datetime import date, datetime
from typing import List
from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, Field

from odoo import SUPERUSER_ID, api, fields
from odoo.modules.registry import RegistryManager


class ForecastFilter(BaseModel):
    product_ids: List[int] = Field(default_factory=list, description="Các ID sản phẩm cần lấy forecast")
    warehouse_ids: List[int] = Field(default_factory=list, description="Các ID kho cần lấy forecast")
    start_date: date = Field(..., description="Ngày bắt đầu (YYYY-MM-DD)")
    end_date: date = Field(..., description="Ngày kết thúc (YYYY-MM-DD)")


class ForecastRecord(BaseModel):
    product_id: int = Field(..., description="ID sản phẩm")
    warehouse_id: int = Field(..., description="ID kho")
    forecast_date: date = Field(..., description="Ngày phát sinh dự báo")
    forecast_qty: float = Field(..., description="Số lượng dự báo")


def create_app(db_name: str, superuser_id: int = SUPERUSER_ID) -> FastAPI:
    if not db_name:
        raise ValueError("Không thể khởi tạo FastAPI khi thiếu database.")

    app = FastAPI(
        title="Forecast API",
        description="API forecast theo danh sách sản phẩm, kho và thời gian.",
        version="1.0.0",
        contact={"name": "CEV"},
    )
    app.state.odoo_db_name = db_name
    app.state.odoo_superuser = superuser_id

    def get_registry():
        registry = RegistryManager.get(app.state.odoo_db_name)
        if not registry:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Không thể khởi tạo registry Odoo.",
            )
        return registry

    def odoo_env(registry=Depends(get_registry)):
        with api.Environment.manage():
            with registry.cursor() as cr:
                yield api.Environment(cr, app.state.odoo_superuser, {})

    @app.get("/health", summary="Kiểm tra tình trạng server")
    def health_check():
        return {"status": "ok", "database": app.state.odoo_db_name}

    @app.post(
        "/forecast",
        response_model=List[ForecastRecord],
        summary="Lấy forecast theo sản phẩm và kho",
    )
    def forecast_endpoint(filters: ForecastFilter, env=Depends(odoo_env)):
        if filters.start_date > filters.end_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="start_date phải nhỏ hơn hoặc bằng end_date.",
            )

        try:
            return compute_forecast(env, filters)
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=str(exc),
            ) from exc

    return app


def compute_forecast(env, filters: ForecastFilter) -> List[ForecastRecord]:
    domain = [
        ("state", "=", "forecast"),
        ("date", ">=", filters.start_date),
        ("date", "<=", filters.end_date),
    ]
    if filters.product_ids:
        domain.append(("product_id", "in", filters.product_ids))
    if filters.warehouse_ids:
        domain.append(("warehouse_id", "in", filters.warehouse_ids))

    read_fields = ["product_qty:sum"]
    groupby = ["date:day", "product_id", "warehouse_id"]

    data = env["report.stock.quantity"].read_group(
        domain,
        read_fields,
        groupby,
        lazy=False,
    )

    records: List[ForecastRecord] = []
    for row in data:
        product = row.get("product_id")
        warehouse = row.get("warehouse_id")
        if not product or not warehouse:
            continue

        date_info = row.get("__range", {}).get("date:day")
        forecast_date_raw = date_info.get("from") if date_info else None
        if not forecast_date_raw:
            continue

        if isinstance(forecast_date_raw, str):
            forecast_date = fields.Date.from_string(forecast_date_raw)
        elif isinstance(forecast_date_raw, datetime):
            forecast_date = forecast_date_raw.date()
        elif isinstance(forecast_date_raw, date):
            forecast_date = forecast_date_raw
        else:
            continue

        records.append(
            ForecastRecord(
                product_id=product[0],
                warehouse_id=warehouse[0],
                forecast_date=forecast_date,
                forecast_qty=row.get("product_qty", 0.0),
            )
        )

    return records

