# -*- coding: utf-8 -*-
from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    vnpt_indv_config_id = fields.Many2one(
        'l10n_vnpt_individual.config',
        string='Cấu hình VNPT (Individual)',
        domain="[('company_id', '=', id)]",
        help='Cấu hình mặc định khi phát hành hóa đơn điện tử VNPT.',
    )
