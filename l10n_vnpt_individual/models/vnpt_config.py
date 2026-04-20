# -*- coding: utf-8 -*-
import logging
import time
import uuid

import requests
from odoo import api, fields, models, _
from odoo.exceptions import UserError
from odoo.osv import expression

from . import vnpt_soap

_logger = logging.getLogger(__name__)


class L10nVnptIndividualConfig(models.Model):
    _name = 'l10n_vnpt_individual.config'
    _description = 'VNPT E-Invoice Configuration (Individual)'
    _rec_name = 'name'
    _order = 'sequence, id'

    name = fields.Char(required=True, string='Tên cấu hình')
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        'res.company',
        required=True,
        default=lambda self: self.env.company,
        ondelete='cascade',
    )

    api_url = fields.Char(
        required=True,
        string='PublishService URL',
        default='https://[MST]-demo-admin.vnpt-invoice.com.vn/PublishService.asmx',
        help='URL Web Service PublishService.asmx do VNPT cấp.',
    )
    portal_url = fields.Char(
        string='PortalService URL',
        help='Để trống sẽ suy ra từ PublishService (thay bằng PortalService).',
    )

    service_username = fields.Char(required=True, string='Service username')
    service_password = fields.Char(required=True, string='Service password')
    employee_account = fields.Char(required=True, string='Employee account')
    employee_password = fields.Char(required=True, string='Employee password (ACPass)')

    tax_code = fields.Char(required=True, string='Mã số thuế')

    seller_name = fields.Char(string='Tên người bán (Ten)')
    seller_address = fields.Char(string='Địa chỉ người bán')
    seller_phone = fields.Char(string='Điện thoại người bán')
    seller_bank_name = fields.Char(string='Tên ngân hàng')
    seller_bank_account = fields.Char(string='Số TK ngân hàng')

    template_code = fields.Char(required=True, string='Mẫu số', default='1/001')
    serial_number = fields.Char(required=True, string='Ký hiệu', default='C25TAA')

    convert_tcvn3 = fields.Boolean(string='Chuyển TCVN3 → Unicode', default=False)
    auto_send_on_post = fields.Boolean(
        string='Tự động phát hành khi post HĐ',
        default=False,
        help='Khi bật, hóa đơn khách hàng (VN) sẽ gọi VNPT ngay sau khi post.',
    )

    # Statistics
    invoice_count = fields.Integer(compute='_compute_invoice_count')

    @api.model
    def _search_display_name(self, operator, value):
        """Tìm theo tên hoặc mã số thuế."""
        return expression.OR([
            [('name', operator, value)],
            [('tax_code', operator, value)],
        ])

    @api.depends('company_id')
    def _compute_invoice_count(self):
        for rec in self:
            rec.invoice_count = self.env['account.move'].search_count([
                ('vnpt_indv_config_id', '=', rec.id),
            ])

    def action_view_invoices(self):
        self.ensure_one()
        return {
            'name': _('Hóa đơn VNPT'),
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'view_mode': 'list,form',
            'domain': [('vnpt_indv_config_id', '=', self.id)],
            'context': {'default_vnpt_indv_config_id': self.id},
        }

    def _get_cred_dict(self):
        self.ensure_one()
        return {
            'employee_account': self.employee_account,
            'employee_password': self.employee_password,
            'service_username': self.service_username,
            'service_password': self.service_password,
            'template_code': self.template_code,
            'serial_number': self.serial_number,
            'convert_tcvn3': self.convert_tcvn3,
        }

    def _get_seller_data(self):
        self.ensure_one()
        return {
            'name': self.seller_name or '',
            'vat': self.tax_code or '',
            'street': self.seller_address or '',
            'phone': self.seller_phone or '',
            'email': '',
            'bank_name': self.seller_bank_name or '',
            'bank_account': self.seller_bank_account or '',
        }

    def _call_vnpt_api(self, method_name, params):
        self.ensure_one()
        cred = self._get_cred_dict()
        try:
            return vnpt_soap.call_vnpt_api(
                cred,
                self.api_url,
                self.portal_url or '',
                method_name,
                params,
            )
        except requests.exceptions.RequestException as e:
            _logger.exception('VNPT API error')
            raise UserError(_('Không thể kết nối VNPT: %s') % str(e)) from e

    def action_test_connection(self):
        self.ensure_one()
        try:
            result = self._call_vnpt_api('getListInvPattern', {})
        except UserError as err:
            raise UserError(_('Không kết nối được VNPT: %s') % err) from err
        if result and not result.startswith('ERR:'):
            return self._notify_ok(_('Kết nối OK. Phản hồi (rút gọn): %s') % result[:200])
        try:
            result = self._call_vnpt_api('ImportAndPublishInv', {'xmlInvData': '<Invoices/>'})
        except UserError as err:
            raise UserError(_('Không kết nối được VNPT: %s') % err) from err
        if result and (result.startswith('ERR:1') or result.startswith('ERR:7')):
            raise UserError(_('Sai tài khoản VNPT: %s') % vnpt_soap.parse_error(result))
        if result:
            return self._notify_ok(_('Server phản hồi (probe ImportAndPublish — lỗi dữ liệu là bình thường).'))
        raise UserError(_('Không nhận được phản hồi từ VNPT.'))

    def _notify_ok(self, message):
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Thành công'),
                'message': message,
                'type': 'success',
                'sticky': False,
            },
        }

    def import_and_publish_invoice(self, xml_invoice_data, fkey):
        self.ensure_one()
        params = {
            'xmlInvData': xml_invoice_data,
            'pattern': self.template_code,
            'serial': self.serial_number,
        }
        result = self._call_vnpt_api('ImportAndPublishInv', params)
        parsed = vnpt_soap.parse_publish_result(result)
        if not parsed.get('success'):
            raise UserError(_('VNPT: %s') % (parsed.get('error') or parsed.get('raw_result')))
        invoice_no = parsed.get('invoices', {}).get(fkey)
        return {
            'invoice_no': invoice_no,
            'raw_result': result,
            'parsed': parsed,
        }

    def cancel_invoice(self, fkey, reason):
        self.ensure_one()
        params = {
            'fkey': fkey,
            'reason': reason,
            'pattern': self.template_code,
            'serial': self.serial_number,
        }
        result = self._call_vnpt_api('CancelInv', params)
        if result.startswith('ERR:'):
            raise UserError(_('VNPT: %s') % vnpt_soap.parse_error(result))
        return result

    def get_invoice_pdf(self, fkey, wait_before_call=3, max_retries=2, retry_delay=2):
        self.ensure_one()
        params = {'fkey': fkey}
        if wait_before_call > 0:
            time.sleep(wait_before_call)
        for attempt in range(max_retries + 1):
            result = self._call_vnpt_api('downloadInvPDFFkeyNoPay', params)
            if result and not result.startswith('ERR:'):
                return result
            if result and result.startswith('ERR:12') and attempt < max_retries:
                time.sleep(retry_delay)
                continue
            return False
        return False

    @staticmethod
    def generate_fkey():
        return str(uuid.uuid4()).replace('-', '')[:20]
