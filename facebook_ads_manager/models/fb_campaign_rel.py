# -*- coding: utf-8 -*-
"""
Model liên kết Campaign/AdSet từ Facebook (tùy chọn).
Dùng để chọn Campaign/AdSet có sẵn từ Facebook khi tạo Ad.
"""

from odoo import fields, models


class FbCampaignRel(models.Model):
    _name = "fb.campaign.rel"
    _description = "Liên kết Campaign/AdSet Facebook (tùy chọn)"

    name = fields.Char(string="Tên", required=True)
    fb_campaign_id = fields.Char(string="Facebook Campaign ID", help="ID campaign trên Facebook")
    fb_adset_id = fields.Char(string="Facebook Ad Set ID", help="ID ad set trên Facebook")
    config_id = fields.Many2one(
        "fb.config",
        string="Cấu hình Facebook",
        ondelete="cascade",
        required=True,
    )
    active = fields.Boolean(default=True)
