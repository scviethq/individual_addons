# coding: utf-8
# Part of Odoo. See LICENSE file for full copyright and licensing details.
import json
import logging
import requests
import hmac
import hashlib
import base64
from io import BytesIO
from odoo import fields, models, api, _
from odoo.exceptions import ValidationError, UserError

try:
    import qrcode
    QRCODE_AVAILABLE = True
except ImportError:
    QRCODE_AVAILABLE = False
    _logger.warning("qrcode library not available. Install it with: pip install qrcode[pil]")

_logger = logging.getLogger(__name__)

REQUEST_TIMEOUT = 10


class PosPaymentMethod(models.Model):
    _inherit = 'pos.payment.method'

    # FinViet Configuration Fields
    finviet_secret_key = fields.Char(
        string='FinViet Secret key',
        copy=False,
        groups='base.group_erp_manager'
    )
    finviet_merchant_id = fields.Char(
        string='FinViet Merchant ID',
        copy=False
    )
    finviet_terminal_id = fields.Char(
        string='FinViet Terminal ID',
        help='Terminal ID',
        copy=False
    )
    finviet_store_code = fields.Char(
        string='FinViet Store ID',
        help='Store Code',
        copy=False
    )
    finviet_test_mode = fields.Boolean(
        string='FinViet Test Mode',
        default=False,
        help='Enable test mode during development.'
    )
    finviet_latest_response = fields.Char(
        copy=False,
        groups='base.group_erp_manager'
    )

    def _get_payment_terminal_selection(self):
        return super()._get_payment_terminal_selection() + [('finviet', 'FinViet')]

    @api.model
    def _load_pos_data_fields(self, config_id):
        params = super()._load_pos_data_fields(config_id)
        params += ['finviet_terminal_id', 'finviet_merchant_id']
        return params

    @api.constrains('finviet_terminal_id')
    def _check_finviet_terminal_id(self):
        for payment_method in self:
            if not payment_method.finviet_terminal_id:
                continue
            existing_payment_method = self.sudo().search([
                ('id', '!=', payment_method.id),
                ('finviet_terminal_id', '=', payment_method.finviet_terminal_id)
            ], limit=1)
            if existing_payment_method:
                if existing_payment_method.company_id == payment_method.company_id:
                    raise ValidationError(_(
                        'Terminal %(terminal)s đã được sử dụng trên phương thức thanh toán %(payment_method)s.',
                        terminal=payment_method.finviet_terminal_id,
                        payment_method=existing_payment_method.display_name
                    ))
                else:
                    raise ValidationError(_(
                        'Terminal %(terminal)s đã được sử dụng trong công ty %(company)s trên phương thức thanh toán %(payment_method)s.',
                        terminal=payment_method.finviet_terminal_id,
                        company=existing_payment_method.company_id.name,
                        payment_method=existing_payment_method.display_name
                    ))

    def _get_finviet_endpoint(self):
        """Return FinViet API endpoint URL depending on test or live mode"""
        if self.finviet_test_mode:
            return 'https://mgw-test.finviet.com.vn:6868/api/v1'
        return 'https://api.finviet.vn/api/v1'

    def finviet_make_payment_request(self, data):
        """Send payment request to FinViet
        
        :param dict data: Payment data including amount and referenceId
        :return: dict with success/error
        """
        self.ensure_one()
        timestamp_ms = int(fields.Datetime.now().timestamp() * 1000)
        endpoint = f"{self._get_finviet_endpoint()}/payment/init"
        
        payload = {
            'platform': 'web',
            'merchant_code': self.finviet_merchant_id,
            'store_code': self.finviet_store_code,
            'terminal_code': self.finviet_terminal_id,
            'payment_channel': 'qrcode',
            'payment_type': '01',
            'merchant_order_id': data.get('referenceId'),
            'amount': data.get('amount'),
            # 'edc_serial_number': '1234567890',
            'description': 'Thanh toan pos',
            'currency': 'VND',
            'redirect_url': 'http://localhost:8023/pos_finviet/notification',
            'extra_data': {
                'display_data': {},
                'promotion_data': {}
            },
            'purpose_of_transaction': 'thanh_toan_pos',
            'req_time': timestamp_ms
        }

        # Create HMAC-SHA256 signature from json_string and api_key
        secret_key = self.finviet_secret_key
        signature = self._make_signature(payload, secret_key)
        payload['signature'] = signature
        headers = {'Content-Type': 'application/json'}
        
        try:
            response = requests.post(
                endpoint,
                json=payload,
                headers=headers,
                timeout=REQUEST_TIMEOUT
            )
            
            # Handle different HTTP status codes
            if response.status_code != 200:
                try:
                    error_result = response.json()
                    error_msg = error_result.get('message') or error_result.get('errorMessage') or _('Lỗi từ FinViet API')
                    return {'error': str(error_msg)}
                except (ValueError, KeyError):
                    return {'error': _('Lỗi từ FinViet API (HTTP %d)', response.status_code)}
            
            result = response.json()
            
            if result.get('result_code') == '010100':
                data_response = result.get('data', {})
                qrcode_text = data_response.get('qrcode')
                
                # Convert Vietnamese QR code text to QR code image (base64 data URL)
                qr_code_image = None
                if qrcode_text and QRCODE_AVAILABLE:
                    try:
                        qr_code_image = self._generate_qr_code_image(qrcode_text)
                    except Exception as e:
                        _logger.error('Lỗi generate QR code: %s', e)
                        # Fallback: use text and let frontend handle it
                        qr_code_image = qrcode_text
                elif qrcode_text:
                    # If qrcode library is not available, return text to frontend handle
                    qr_code_image = qrcode_text
                
                return {
                    'success': True,
                    'transactionId': data_response.get('transid') or result.get('transid'),
                    'referenceId': result.get('referenceId') or data.get('referenceId'),
                    'qrCode': qr_code_image,
                }
            else:
                error_msg = result.get('message') or result.get('errorMessage') or _('Lỗi không xác định từ FinViet')
                return {'error': str(error_msg)}
                
        except requests.exceptions.RequestException as e:
            _logger.error('Error connecting to FinViet: %s', e)
            return {'error': _('Cannot connect to FinViet. Please check network connection.')}
        except Exception as e:
            _logger.error('Error processing FinViet request: %s', e)
            return {'error': _('Error processing payment request.')}

    def finviet_fetch_payment_status(self, data):
        """Check payment status from FinViet
        
        :param dict data: Data including transactionId or referenceId
        :return: dict with status and payment information
        """
        self.ensure_one()
        endpoint = f"{self._get_finviet_endpoint()}/payment/checktrans"
        timestamp_ms = int(fields.Datetime.now().timestamp() * 1000)
        
        payload = {
            'req_time': timestamp_ms,
            'merchant_order_id': data.get('referenceId'),
            'merchant_code': self.finviet_merchant_id,
        }
        secret_key = self.finviet_secret_key
        signature = self._make_signature(payload, secret_key)
        payload['signature'] = signature
        headers = {'Content-Type': 'application/json'}
        
        try:
            response = requests.post(
                endpoint,
                json=payload,
                headers=headers,
                timeout=REQUEST_TIMEOUT
            )
            
            # Handle different HTTP status codes
            if response.status_code != 200:
                try:
                    error_result = response.json()
                    error_msg = error_result.get('message') or error_result.get('errorMessage')
                    # If it's a transaction cancelled or business logic error
                    if error_msg:
                        return {'error': str(error_msg), 'status': 'cancelled' if 'cancel' in error_msg.lower() else 'failed'}
                    return {'error': _('Lỗi từ FinViet API (HTTP %d)', response.status_code)}
                except (ValueError, KeyError):
                    return {'error': _('Lỗi từ FinViet API (HTTP %d)', response.status_code)}
            
            result = response.json()
            
            if result.get('success') or result.get('result_code') == '010200':
                data_response = result.get('data', {})
                payment_status = data_response.get('status') or data_response.get('payment_status')
                
                # Success statuses
                if payment_status in ['success', 'paid', 'paid_processing']:
                    return {
                        'status': payment_status,
                        'transactionId': data_response.get('transid') or data_response.get('transaction_id'),
                        'authCode': data_response.get('auth_code') or data_response.get('authCode'),
                        'cardLastFourDigit': data_response.get('card_last_four') or data_response.get('cardLastFourDigit'),
                        'referenceId': data_response.get('merchant_order_id') or data_response.get('referenceId'),
                        'amount': data_response.get('amount'),
                        'paymentMode': data_response.get('payment_mode') or data_response.get('paymentMode'),
                        'cardType': data_response.get('card_type') or data_response.get('cardType'),
                        'cardBrand': data_response.get('card_brand') or data_response.get('cardBrand'),
                        'createdTime': data_response.get('created_time') or data_response.get('createdTime'),
                    }
                # Failure statuses
                elif payment_status in ['failed', 'timeout', 'cancelled']:
                    error_msg = result.get('message') or data_response.get('message')
                    if payment_status == 'timeout':
                        error_msg = error_msg or _('Giao dịch hết hạn thanh toán')
                    elif payment_status == 'cancelled':
                        error_msg = error_msg or _('Giao dịch đã bị hủy')
                    else:
                        error_msg = error_msg or _('Giao dịch FinViet thất bại')
                    return {
                        'error': error_msg,
                        'status': payment_status
                    }
                # Processing statuses - continue polling
                elif payment_status in ['initial', 'processing']:
                    return {'status': payment_status}
                else:
                    # Trạng thái không xác định - tiếp tục polling
                    return {'status': payment_status or 'processing'}
            else:
                error_msg = result.get('message') or result.get('errorMessage') or _('Lỗi không xác định từ FinViet')
                return {'error': str(error_msg)}
                
        except requests.exceptions.Timeout:
            _logger.error('Timeout connecting to FinViet')
            return {'error': _('Timeout connecting to FinViet. Please try again.')}
        except requests.exceptions.ConnectionError as e:
            _logger.error('Error connecting to FinViet: %s', e)
            return {'error': _('Cannot connect to FinViet. Please check network connection.')}
        except requests.exceptions.RequestException as e:
            _logger.error('Error sending request to FinViet: %s', e)
            return {'error': _('Error sending request to FinViet.')}
        except Exception as e:
            _logger.error('Error processing FinViet request: %s', e)
            return {'error': _('Error processing payment status request.')}

    def finviet_cancel_payment_request(self, data):
        """Cancel payment request
        
        :param dict data: Data including transactionId or referenceId
        :return: dict with result
        """
        self.ensure_one()
        endpoint = f"{self._get_finviet_endpoint()}/payment/cancel"
        timestamp_ms = int(fields.Datetime.now().timestamp() * 1000)

        payload = {
            'req_time': timestamp_ms,
            'merchant_order_id': data.get('referenceId'),
            'merchant_code': self.finviet_merchant_id,
            'store_code': self.finviet_store_code
        }
        signature = self._make_signature(payload, self.finviet_secret_key)
        payload['signature'] = signature
        headers = {
            'Content-Type': 'application/json'
        }
        
        try:
            response = requests.post(
                endpoint,
                json=payload,
                headers=headers,
                timeout=REQUEST_TIMEOUT
            )
            
            # Handle different HTTP status codes
            if response.status_code != 200:
                try:
                    error_result = response.json()
                    error_msg = error_result.get('message') or error_result.get('errorMessage') or _('Lỗi hủy giao dịch')
                    return {'error': str(error_msg)}
                except (ValueError, KeyError):
                    return {'error': _('Lỗi hủy giao dịch (HTTP %d)', response.status_code)}
            
            result = response.json()
            
            if result.get('result_code') == '011600':
                return {'success': True, 'message': _('Đã hủy giao dịch FinViet thành công')}
            else:
                error_msg = result.get('message') or result.get('errorMessage') or _('Lỗi hủy giao dịch')
                return {'error': str(error_msg)}
                
        except requests.exceptions.Timeout:
            _logger.error('Timeout connecting to FinViet')
            return {'error': _('Timeout connecting to FinViet. Please try again.')}
        except requests.exceptions.ConnectionError as e:
            _logger.error('Error connecting to FinViet: %s', e)
            return {'error': _('Cannot connect to FinViet. Please check network connection.')}
        except requests.exceptions.RequestException as e:
            _logger.error('Error sending request to FinViet: %s', e)
            return {'error': _('Error sending request to FinViet.')}
        except Exception as e:
            _logger.error('Error processing FinViet request: %s', e)
            return {'error': _('Error processing payment cancellation request.')}

    def get_latest_finviet_status(self):
        """Get latest FinViet response status"""
        self.ensure_one()
        latest_response = self.sudo().finviet_latest_response
        return json.loads(latest_response) if latest_response else False

    def _make_signature(self, payload, secret_key):
        sorted_keys = sorted(payload.keys())
        # json_string = json.dumps(payload, sort_keys=True, separators=(',', ':'))
        values = []

        for k in sorted_keys:
            val = payload[k]
            if isinstance(val, dict):
                val_str = json.dumps(val, separators=(',', ':'), sort_keys=True)
            else:
                val_str = str(val)
            values.append(val_str)
        json_string = "".join(values)

        # Create HMAC-SHA256 signature from json_string and api_key
        signature = hmac.new(
            secret_key.encode('utf-8'),
            msg=json_string.encode('utf-8'),
            digestmod=hashlib.sha256
        ).hexdigest()
        return signature

    def _generate_qr_code_image(self, qr_text):
        """Generate QR code image from text and return base64 data URL"""
        if not QRCODE_AVAILABLE:
            return None
        
        # Create QR code from text
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(qr_text)
        qr.make(fit=True)
        
        # Create image
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to base64
        buffered = BytesIO()
        img.save(buffered, format="PNG")
        img_str = base64.b64encode(buffered.getvalue()).decode()
        
        # Return data URL
        return f"data:image/png;base64,{img_str}"
