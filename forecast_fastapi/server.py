import logging
import os
import threading
from typing import Optional

_logger = logging.getLogger(__name__)

_SERVER_THREAD: Optional[threading.Thread] = None
_SERVER_LOCK = threading.Lock()


def ensure_fastapi_server(db_name: str, port: int = 8099, superuser_id: int = 1) -> None:
    """Đảm bảo server FastAPI đã chạy."""
    if not db_name:
        raise ValueError("Thiếu tên database để khởi động FastAPI.")

    with _SERVER_LOCK:
        global _SERVER_THREAD
        if _SERVER_THREAD and _SERVER_THREAD.is_alive():
            _logger.info("FastAPI đã chạy trên cổng %s.", port)
            return

        def _run():
            try:
                from uvicorn import Config, Server

                from .fastapi_app import create_app
            except ImportError:
                _logger.exception(
                    "Không thể import fastapi/uvicorn. Vui lòng cài đặt `pip install fastapi uvicorn`."
                )
                return

            app = create_app(db_name=db_name, superuser_id=superuser_id)

            config = Config(
                app=app,
                host=os.environ.get("FORECAST_FASTAPI_HOST", "0.0.0.0"),
                port=port,
                log_level=os.environ.get("FORECAST_FASTAPI_LOG_LEVEL", "info"),
                reload=False,
            )
            server = Server(config)
            _logger.info(
                "Khởi động FastAPI Forecast trên %s:%s cho database %s",
                config.host,
                config.port,
                db_name,
            )
            try:
                server.run()
            except Exception:
                _logger.exception("FastAPI Forecast gặp lỗi không mong muốn.")

        _SERVER_THREAD = threading.Thread(
            target=_run,
            name=f"ForecastFastAPI-{db_name}",
            daemon=True,
        )
        _SERVER_THREAD.start()

