from odoo import models, fields

class ProductProduct(models.Model):
    _inherit = 'product.product'

    variant_description_sale = fields.Text(
        string="Variant Sales Description"
    )