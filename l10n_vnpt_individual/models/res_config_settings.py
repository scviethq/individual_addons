# -*- coding: utf-8 -*-
from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    vnpt_indv_config_id = fields.Many2one(
        related='company_id.vnpt_indv_config_id',
        readonly=False,
        string='Cấu hình VNPT mặc định',
    )
