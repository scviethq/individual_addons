# coding: utf-8
# Part of Odoo. See LICENSE file for full copyright and licensing details.
import json
import logging
import pprint
from odoo import http
from odoo.http import request

_logger = logging.getLogger(__name__)


class PosFinVietController(http.Controller):

    @http.route('/pos_finviet/notification', type='json', methods=['POST'], auth='public', csrf=False, save_session=False)
    def notification(self):
        """Xử lý webhook/notification từ FinViet"""
        try:
            data = json.loads(request.httprequest.data)
            _logger.info('Notification nhận được từ FinViet:\n%s', pprint.pformat(data))
            
            # TODO: Xác thực webhook signature nếu FinViet cung cấp
            # if not self._verify_signature(data):
            #     _logger.warning('Invalid FinViet notification signature')
            #     return
            
            # Lấy thông tin từ notification
            merchant_id = data.get('merchantId')
            terminal_id = data.get('terminalId')
            transaction_id = data.get('transactionId') or data.get('transaction_id')
            reference_id = data.get('referenceId') or data.get('reference_id')
            
            if not terminal_id:
                _logger.warning('FinViet notification thiếu terminalId')
                return
            
            # Tìm payment method tương ứng
            finviet_pm_sudo = request.env['pos.payment.method'].sudo().search([
                ('finviet_terminal_id', '=', terminal_id)
            ], limit=1)
            
            if not finviet_pm_sudo:
                _logger.warning('FinViet notification cho terminal không được đăng ký trong Odoo: %s', terminal_id)
                return
            
            # Lưu response để POS có thể lấy
            finviet_pm_sudo.finviet_latest_response = json.dumps(data)
            
            # Thông báo cho POS session nếu có
            if transaction_id and '--' in str(transaction_id):
                # Format: uuid--session_id
                transaction_id_parts = str(transaction_id).split('--')
                if len(transaction_id_parts) == 2:
                    try:
                        pos_session_id = int(transaction_id_parts[1])
                        pos_session_sudo = request.env["pos.session"].sudo().browse(pos_session_id)
                        if pos_session_sudo.exists():
                            pos_session_sudo.config_id._notify("FINVIET_LATEST_RESPONSE", pos_session_sudo.config_id.id)
                    except (ValueError, TypeError):
                        pass
            
            return {'status': 'accepted'}
            
        except json.JSONDecodeError:
            _logger.error('FinViet notification không phải JSON hợp lệ')
            return {'status': 'error', 'message': 'Invalid JSON'}
        except Exception as e:
            _logger.error('Lỗi xử lý FinViet notification: %s', e)
            return {'status': 'error', 'message': str(e)}
