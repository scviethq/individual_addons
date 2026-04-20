import logging
import os
import threading

from odoo import SUPERUSER_ID, api, models
from odoo.tools import config

from ..server import ensure_fastapi_server

_logger = logging.getLogger(__name__)


class ForecastFastAPIBootstrap(models.AbstractModel):
    _name = "forecast.fastapi.bootstrap"
    _description = "Bootstrap FastAPI Forecast Server"

    _server_lock = threading.Lock()
    _server_started = False

    def _register_hook(self):
        res = super()._register_hook()

        if config.get("test_disable"):
            _logger.info("Bỏ qua khởi động FastAPI trong chế độ test.")
            return res

        with self._server_lock:
            if self._server_started:
                return res

            db_name = self.env.cr.dbname
            port = int(os.environ.get("FORECAST_FASTAPI_PORT", "8099"))
            ensure_fastapi_server(db_name=db_name, port=port, superuser_id=SUPERUSER_ID)
            self._server_started = True
        return res

