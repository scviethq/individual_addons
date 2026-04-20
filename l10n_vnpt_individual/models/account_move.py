# -*- coding: utf-8 -*-
import logging
import re

from odoo import api, fields, models, _
from odoo.exceptions import UserError

from .vnpt_xml_tt78 import build_tt78_invoice_xml

_logger = logging.getLogger(__name__)


class AccountMove(models.Model):
    _inherit = 'account.move'

    vnpt_indv_config_id = fields.Many2one(
        'l10n_vnpt_individual.config',
        string='Cấu hình VNPT',
        copy=False,
        domain="[('company_id', '=', company_id)]",
    )
    vnpt_indv_fkey = fields.Char(string='Fkey', copy=False, readonly=True)
    vnpt_indv_invoice_no = fields.Char(string='Số HĐ VNPT', copy=False, readonly=True)
    vnpt_indv_state = fields.Selection([
        ('draft', 'Chưa gửi'),
        ('sent', 'Đã phát hành'),
        ('cancelled', 'Đã hủy'),
    ], string='Trạng thái VNPT', copy=False, readonly=True)
    vnpt_indv_pdf = fields.Binary(string='PDF VNPT', copy=False, attachment=True)
    vnpt_indv_pdf_filename = fields.Char(compute='_compute_vnpt_indv_filenames')
    vnpt_indv_raw_response = fields.Text(string='Phản hồi VNPT', copy=False, readonly=True)

    @api.depends('vnpt_indv_invoice_no', 'vnpt_indv_fkey', 'name')
    def _compute_vnpt_indv_filenames(self):
        for move in self:
            base = move.vnpt_indv_invoice_no or move.vnpt_indv_fkey or move.name or 'invoice'
            move.vnpt_indv_pdf_filename = f'{base.replace("/", "_")}.pdf'

    @staticmethod
    def _vnpt_indv_clean_product_name(name):
        if not name:
            return ''
        return re.sub(r'^\[.*?\]\s*', '', name).strip()

    def _vnpt_indv_get_config(self):
        self.ensure_one()
        if self.vnpt_indv_config_id:
            return self.vnpt_indv_config_id
        if self.company_id.vnpt_indv_config_id:
            return self.company_id.vnpt_indv_config_id
        cfg = self.env['l10n_vnpt_individual.config'].search([
            ('company_id', '=', self.company_id.id),
            ('active', '=', True),
        ], limit=1)
        if not cfg:
            raise UserError(_('Chưa có cấu hình VNPT cho công ty %s') % self.company_id.name)
        return cfg

    def _vnpt_indv_pretax_unit(self, line):
        if not line.quantity:
            return 0.0
        discount_factor = 1.0 - (line.discount or 0.0) / 100.0
        if discount_factor > 0:
            return line.price_subtotal / (line.quantity * discount_factor)
        return line.price_subtotal / line.quantity

    def _vnpt_indv_build_xml(self, fkey):
        self.ensure_one()
        config = self._vnpt_indv_get_config()
        seller = config._get_seller_data()
        currency_rounding = self.currency_id.rounding or 1.0
        currency_code = self.currency_id.name or 'VND'

        invoice_lines = self.invoice_line_ids.filtered(lambda l: l.display_type == 'product')
        if not invoice_lines:
            raise UserError(_('Hóa đơn cần ít nhất một dòng sản phẩm để gửi VNPT.'))

        lines = []
        for line in invoice_lines:
            if line.product_id.product_tmpl_id.type == 'combo':
                continue
            tax_rate = sum(t.amount for t in line.tax_ids if t.amount_type == 'percent')
            lines.append({
                'product_code': line.product_id.default_code or '',
                'product_name': self._vnpt_indv_clean_product_name(line.name),
                'uom_name': line.product_uom_id.name or 'Cái',
                'qty': int(round(float(line.quantity), 0)),
                'price_unit': round(float(self._vnpt_indv_pretax_unit(line)), 3),
                'is_free': False,
                'line_discount_pct': line.discount or 0.0,
                'tax_rate': tax_rate,
            })

        p = self.partner_id
        if p.is_company:
            company_name, person_name = p.name or '', ''
        elif p.parent_id:
            company_name, person_name = p.parent_id.name or '', p.name or ''
        else:
            company_name, person_name = '', p.name or 'Khách lẻ'

        partner_info = {
            'company_name': company_name,
            'person_name': person_name,
            'vat': p.vat or '',
            'street': p.contact_address or '',
            'ref': p.ref or 'KL',
            'phone': p.phone or '',
            'email': p.email or '',
            'company_registry': p.company_registry or '',
        }

        return build_tt78_invoice_xml(
            fkey=fkey,
            seller=seller,
            partner=partner_info,
            lines=lines,
            order_discount_total=0.0,
            currency_rounding=currency_rounding,
            currency_code=currency_code,
            expected_totals={'tax': self.amount_tax, 'total': self.amount_total, 'ref': self.name},
        )

    def _vnpt_indv_send_to_vnpt(self, fetch_pdf=False):
        self.ensure_one()
        if self.state != 'posted':
            raise UserError(_('Chỉ gửi được hóa đơn đã post.'))
        if self.move_type not in ('out_invoice', 'out_refund'):
            raise UserError(_('Chỉ hóa đơn bán / hoàn tiền.'))
        if self.vnpt_indv_state == 'sent':
            raise UserError(_('Hóa đơn đã phát hành trên VNPT.'))
        if self.company_id.country_id.code != 'VN':
            raise UserError(_('Chỉ áp dụng cho công ty Việt Nam.'))

        config = self._vnpt_indv_get_config()
        fkey = self.env['l10n_vnpt_individual.config'].generate_fkey()
        self.vnpt_indv_fkey = fkey

        xml_data = self._vnpt_indv_build_xml(fkey)
        _logger.info('VNPT XML %s:\n%s', self.name, xml_data)

        result = config.import_and_publish_invoice(xml_data, fkey)
        invoice_no = result.get('invoice_no')

        self.write({
            'vnpt_indv_config_id': config.id,
            'vnpt_indv_invoice_no': invoice_no,
            'vnpt_indv_state': 'sent',
            'vnpt_indv_raw_response': result.get('raw_result'),
        })
        self.message_post(body=_('Đã phát hành VNPT. Số: %s') % (invoice_no or fkey))

        if fetch_pdf:
            pdf_b64 = config.get_invoice_pdf(fkey)
            if pdf_b64:
                self.vnpt_indv_pdf = pdf_b64

        return True

    def action_vnpt_indv_send(self):
        self.ensure_one()
        self._vnpt_indv_send_to_vnpt(fetch_pdf=False)
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_vnpt_indv_fetch_pdf(self):
        self.ensure_one()
        if self.vnpt_indv_state != 'sent' or not self.vnpt_indv_fkey:
            raise UserError(_('Cần hóa đơn đã phát hành và có fkey.'))
        config = self._vnpt_indv_get_config()
        pdf_b64 = config.get_invoice_pdf(self.vnpt_indv_fkey)
        if not pdf_b64:
            raise UserError(_('Không tải được PDF từ VNPT.'))
        self.vnpt_indv_pdf = pdf_b64
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('OK'),
                'message': _('Đã tải PDF.'),
                'type': 'success',
                'sticky': False,
            },
        }

    def action_vnpt_indv_download_pdf(self):
        self.ensure_one()
        if not self.vnpt_indv_pdf:
            raise UserError(_('Chưa có file PDF.'))
        return {
            'type': 'ir.actions.act_url',
            'url': (
                f'/web/content?model=account.move&id={self.id}'
                f'&field=vnpt_indv_pdf&filename_field=vnpt_indv_pdf_filename&download=true'
            ),
            'target': 'new',
        }

    def _post(self, soft=True):
        posted = super()._post(soft=soft)
        for move in posted:
            if not move._vnpt_indv_should_auto_send():
                continue
            try:
                move._vnpt_indv_send_to_vnpt(fetch_pdf=False)
            except Exception as err:
                _logger.exception('VNPT auto-send failed')
                move.message_post(
                    body=_('Tự động phát hành VNPT thất bại: %s') % str(err),
                    message_type='notification',
                )
        return posted

    def _vnpt_indv_should_auto_send(self):
        self.ensure_one()
        if self.move_type not in ('out_invoice', 'out_refund'):
            return False
        if self.company_id.country_id.code != 'VN':
            return False
        if self.vnpt_indv_state == 'sent':
            return False
        try:
            cfg = self._vnpt_indv_get_config()
        except UserError:
            return False
        return bool(cfg.auto_send_on_post)
