# -*- coding: utf-8 -*-
"""
Model quản lý bài viết quảng cáo Facebook.
Tiêu đề, nội dung, hình ảnh, link URL, trạng thái draft/published.
Có phương thức đẩy lên Facebook: upload ảnh -> tạo Ad Creative -> tạo Ad.
"""

import base64
import tempfile
import logging
from odoo import api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class FbPost(models.Model):
    _name = "fb.post"
    _description = "Bài viết quảng cáo Facebook"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    # Trạng thái: nháp / đã đăng
    state = fields.Selection(
        [
            ("draft", "Nháp"),
            ("published", "Đã đăng"),
        ],
        string="Trạng thái",
        default="draft",
        required=True,
        tracking=True,
    )

    name = fields.Char(string="Tiêu đề", required=True, tracking=True)
    content = fields.Text(string="Nội dung quảng cáo", tracking=True)
    image = fields.Binary(string="Hình ảnh quảng cáo", attachment=True)
    image_filename = fields.Char(string="Tên file ảnh")
    link_url = fields.Char(string="Link URL", help="URL đích khi click quảng cáo")

    config_id = fields.Many2one(
        "fb.config",
        string="Cấu hình Facebook",
        ondelete="restrict",
        required=True,
        tracking=True,
    )
    adset_id = fields.Char(
        string="Ad Set ID",
        help="ID Ad Set trên Facebook (bắt buộc để tạo Ad). VD: 123456789",
        tracking=True,
    )

    # Lưu ID từ Facebook sau khi đẩy
    fb_ad_creative_id = fields.Char(string="Facebook Ad Creative ID", readonly=True)
    fb_ad_id = fields.Char(string="Facebook Ad ID", readonly=True)

    def action_send_to_facebook(self):
        """
        Đẩy bài viết lên Facebook Ads:
        1. Upload ảnh lên Facebook Ad Images
        2. Tạo Ad Creative với nội dung và ảnh
        3. Tạo Ad gắn vào Ad Set ID đã cấu hình
        """
        self.ensure_one()
        if not self.config_id:
            raise UserError("Vui lòng chọn cấu hình Facebook.")
        if not self.adset_id:
            raise UserError("Vui lòng nhập Ad Set ID để tạo quảng cáo.")

        config = self.config_id
        try:
            from facebook_business.api import FacebookAdsApi
            from facebook_business.adobjects.adaccount import AdAccount
            from facebook_business.adobjects.adimage import AdImage
            from facebook_business.adobjects.adcreative import AdCreative
            from facebook_business.adobjects.ad import Ad

            FacebookAdsApi.init(
                app_id=config.app_id,
                app_secret=config.app_secret,
                access_token=config.access_token,
            )
            account = AdAccount(config.ad_account_id)

            # Bước 1: Upload ảnh lên Facebook Ad Images
            image_hash = None
            if self.image:
                with tempfile.NamedTemporaryFile(
                    suffix=".png", delete=False
                ) as tmp:
                    tmp.write(base64.b64decode(self.image))
                    tmp_path = tmp.name
                try:
                    with open(tmp_path, "rb") as f:
                        image = account.create_ad_image(params={"bytes": f})
                    # API trả về dict có key images -> bytes -> hash
                    images = image.get("images") or {}
                    if isinstance(images, dict):
                        for k, v in (images.get("bytes") or images).items() if isinstance(
                            images.get("bytes"), dict
                        ) else list(images.items()):
                            if isinstance(v, dict) and v.get("hash"):
                                image_hash = v["hash"]
                                break
                    if not image_hash and isinstance(images, dict):
                        first = list(images.values())[0] if images else {}
                        image_hash = first.get("hash") if isinstance(first, dict) else None
                finally:
                    import os
                    try:
                        os.unlink(tmp_path)
                    except OSError:
                        pass
                if not image_hash:
                    raise UserError("Không lấy được hash ảnh sau khi upload.")

            page_id = (config.page_id or "").strip() or None
            if not page_id:
                raise UserError("Trong Cấu hình Facebook, vui lòng nhập Facebook Page ID.")

            # Bước 2: Tạo Ad Creative
            link_data = {
                "link": self.link_url or "https://www.facebook.com",
                "message": self.content or "",
            }
            if image_hash:
                link_data["image_hash"] = image_hash
            creative_params = {
                "name": self.name or "Creative from Odoo",
                "object_story_spec": {
                    "page_id": page_id,
                    "link_data": link_data,
                },
            }

            creative = account.create_ad_creative(params=creative_params)
            creative_id = creative.get("id")
            if not creative_id:
                raise UserError("Tạo Ad Creative thất bại.")

            # Bước 3: Tạo Ad gắn vào Ad Set
            ad_params = {
                "name": self.name or "Ad from Odoo",
                "adset_id": self.adset_id,
                "creative": {"creative_id": creative_id},
                "status": "ACTIVE",
            }
            ad = account.create_ad(params=ad_params)
            ad_id = ad.get("id")
            if not ad_id:
                raise UserError("Tạo Ad thất bại.")

            self.write({
                "fb_ad_creative_id": creative_id,
                "fb_ad_id": ad_id,
                "state": "published",
            })
            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": "Đăng quảng cáo thành công",
                    "message": f"Ad ID: {ad_id}, Creative ID: {creative_id}",
                    "type": "success",
                    "sticky": False,
                },
            }

        except UserError:
            raise
        except ImportError as e:
            _logger.exception("Thiếu thư viện facebook-business")
            raise UserError(
                "Chưa cài thư viện facebook-business. Chạy: pip install facebook-business"
            ) from e
        except Exception as e:
            _logger.exception("Lỗi khi đẩy bài viết lên Facebook")
            raise UserError(f"Lỗi Facebook Ads: {e}") from e

