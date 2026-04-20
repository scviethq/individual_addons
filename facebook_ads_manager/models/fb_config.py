# -*- coding: utf-8 -*-
"""
Model cấu hình kết nối Facebook Marketing API.
Lưu App ID, App Secret, Access Token, Ad Account ID và cung cấp nút kiểm tra kết nối.
"""

from odoo import api, fields, models
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)


class FbConfig(models.Model):
    _name = "fb.config"
    _description = "Cấu hình Facebook Ads API"
    _rec_name = "display_name"

    # Trường cấu hình
    app_id = fields.Char(string="App ID", required=True, help="Facebook App ID từ Developer Console")
    app_secret = fields.Char(string="App Secret", required=True, help="Facebook App Secret")
    access_token = fields.Char(string="Access Token", required=True, help="Access Token có quyền ads_management")
    ad_account_id = fields.Char(
        string="Ad Account ID",
        required=True,
        help="ID tài khoản quảng cáo (vd: act_123456789)",
    )
    page_id = fields.Char(
        string="Facebook Page ID",
        help="ID trang Facebook (dùng cho Ad Creative, link_data)",
    )
    active = fields.Boolean(default=True)
    company_id = fields.Many2one("res.company", string="Công ty", default=lambda self: self.env.company)

    display_name = fields.Char(
        string="Tên hiển thị",
        compute="_compute_display_name",
        store=True,
        readonly=True,
    )

    @api.depends("ad_account_id", "company_id")
    def _compute_display_name(self):
        for rec in self:
            name = rec.ad_account_id or "Cấu hình Facebook"
            if rec.company_id:
                name = f"{name} ({rec.company_id.name})"
            rec.display_name = name

    def action_test_connection(self):
        """Kiểm tra kết nối tới Facebook Marketing API."""
        self.ensure_one()
        try:
            from facebook_business.api import FacebookAdsApi
            from facebook_business.adobjects.adaccount import AdAccount

            FacebookAdsApi.init(
                app_id=self.app_id,
                app_secret=self.app_secret,
                access_token=self.access_token,
            )
            account = AdAccount(self.ad_account_id)
            # Gọi API đơn giản để kiểm tra quyền
            account.api_get(fields=["name", "account_status"])
        except ImportError as e:
            _logger.exception("Thiếu thư viện facebook-business")
            raise UserError(
                "Chưa cài thư viện facebook-business. Chạy: pip install facebook-business"
            ) from e
        except Exception as e:
            _logger.exception("Lỗi kết nối Facebook API")
            raise UserError(f"Không thể kết nối Facebook Ads: {e}") from e
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": "Kết nối thành công",
                "message": "Cấu hình Facebook Ads đã được xác thực.",
                "type": "success",
                "sticky": False,
            },
        }
