from odoo import models, fields, api


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    variant_description_sale = fields.Text(
        string="Variant Description",
        compute="_compute_variant_description",
        store=True,          # Must be stored so it copies to invoice line
        readonly=False,      # Allow manual override per line
    )

    @api.depends('product_id')
    def _compute_variant_description(self):
        for line in self:
            line.variant_description_sale = (
                line.product_id.variant_description_sale or ''
            )

    # ----------------------------------------------------------------
    # Copy variant_description_sale into the invoice line when invoicing
    # ----------------------------------------------------------------
    def _prepare_invoice_line(self, **optional_values):
        """Inject variant_description_sale into the invoice line values."""
        vals = super()._prepare_invoice_line(**optional_values)
        if self.variant_description_sale:
            vals['variant_description_sale'] = self.variant_description_sale
        return vals