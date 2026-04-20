from odoo import models, fields


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    variant_description_sale = fields.Text(
        string="Variant Description",
        help="Variant description copied from the originating sale order line.",
    )