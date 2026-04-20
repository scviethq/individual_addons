# -*- coding: utf-8 -*-
from odoo import models, fields


class ExternalCodeMixin(models.AbstractModel):
    _name = 'external.code.mixin'
    _description = 'External Code Mixin'

    external_code = fields.Char(string="External Code")

    _sql_constraints = [
        ('unique_external_code', 'unique(external_code)', 'External code must be unique!')
    ]

class ProductProduct(models.Model):
    _inherit = ['product.product', 'external.code.mixin']

class UomUom(models.Model):
    _inherit = ['uom.uom', 'external.code.mixin']