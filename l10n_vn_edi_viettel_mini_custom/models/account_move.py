# -*- coding: utf-8 -*-

from odoo import _, fields, models
from odoo.exceptions import UserError


class AccountMove(models.Model):
    _inherit = "account.move"

    def button_request_cancel(self):
        """TT78: do not cancel issued e-invoices; create a decreasing adjustment (credit note) instead."""
        vn_sent = self.filtered(lambda m: m.country_code == "VN" and m._l10n_vn_edi_is_sent() and m.l10n_vn_edi_invoice_state != "canceled")
        if vn_sent and vn_sent == self:
            action = self.env["ir.actions.actions"]._for_xml_id("account.action_view_account_move_reversal")
            action["context"] = {
                **self.env.context,
                "active_model": "account.move",
                "active_ids": vn_sent.ids,
                "default_reason": _("Cancel e-invoice (TT78) - create decreasing adjustment"),
                "default_l10n_vn_edi_adjustment_type": "1",
                "default_l10n_vn_edi_agreement_document_name": "NA",
                "default_l10n_vn_edi_agreement_document_date": fields.Datetime.now(),
            }
            return action
        return super().button_request_cancel()

    def _l10n_vn_edi_cancel_invoice(self, *args, **kwargs):
        """Hard block Viettel cancel API for TT78 compliance."""
        raise UserError(
            _("Theo Thông tư 78, không được hủy hoá đơn điện tử đã phát hành. Vui lòng tạo hoá đơn điều chỉnh giảm (credit note) để thay thế thao tác hủy.")
        )

    def _l10n_vn_edi_add_buyer_information(self, json_values):
        super()._l10n_vn_edi_add_buyer_information(json_values)
        self.ensure_one()

        buyer_info = json_values.get("buyerInfo")
        if not buyer_info:
            return

        partner_custom = (self.partner_id.einvoice_name_vn or "").strip()
        if partner_custom:
            buyer_info["buyerName"] = partner_custom

        commercial_partner = self.commercial_partner_id
        is_individual = getattr(commercial_partner, "company_type", False) == "person" or not commercial_partner.is_company
        commercial_custom = (commercial_partner.einvoice_name_vn or "").strip()
        use_custom_field = bool(partner_custom or commercial_custom)

        # Only apply the "retail" behavior (blank legal name for individuals) when the new field is defined.
        # Otherwise, keep the original behavior from the base module (can show both buyer and company names).
        if is_individual and use_custom_field:
            buyer_info["buyerLegalName"] = ""
            return

        if commercial_custom:
            buyer_info["buyerLegalName"] = commercial_custom

    def _l10n_vn_edi_add_general_invoice_information(self, json_values):
        super()._l10n_vn_edi_add_general_invoice_information(json_values)
        self.ensure_one()
        if self.country_code == "VN" and self.move_type == "out_refund":
            json_values.setdefault("generalInvoiceInfo", {})["adjustedNote"] = "Điều chỉnh giảm tiền"

    def _l10n_vn_edi_add_item_information(self, json_values):
        """TT78: decreasing adjustments (out_refund) keep quantity & unitPrice positive;
        isIncreaseItem=False (already set by base module) tells Viettel this is a decrease.
        Also uses variant_description_sale as itemName when available."""
        super()._l10n_vn_edi_add_item_information(json_values)
        self.ensure_one()

        item_info = json_values.get("itemInfo") or []
        product_lines = self.invoice_line_ids.filtered(lambda ln: ln.display_type == "product")
        for item, line in zip(item_info, product_lines):
            variant_desc = (line.variant_description_sale or "").strip()
            if variant_desc:
                item["itemName"] = variant_desc

        if self.country_code != "VN" or self.move_type != "out_refund":
            return

        for item in item_info:
            for key in ("unitPrice", "quantity", "itemTotalAmountWithoutTax", "taxAmount",
                        "itemTotalAmountAfterDiscount", "itemTotalAmountWithTax", "adjustmentTaxAmount"):
                if key in item:
                    item[key] = abs(item[key])
            item["isIncreaseItem"] = False

