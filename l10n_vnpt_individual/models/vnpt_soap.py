# -*- coding: utf-8 -*-
"""VNPT SOAP helpers — tách riêng để unit test không cần Odoo registry."""
import logging
import re
from xml.sax.saxutils import escape as xml_escape

import requests

_logger = logging.getLogger(__name__)

VNPT_ERROR_CODES = {
    '1': 'Tài khoản đăng nhập sai hoặc không có quyền',
    '3': 'Dữ liệu XML đầu vào không đúng quy định',
    '5': 'Dữ liệu hóa đơn không hợp lệ',
    '6': 'Dải hóa đơn không đủ số lượng để phát hành',
    '7': 'Username/password của khách hàng không hợp lệ',
    '12': 'Hóa đơn chưa sẵn sàng, vui lòng thử lại sau',
    '13': 'Lỗi trùng fkey (hóa đơn đã tồn tại trên hệ thống)',
    '20': 'Mẫu số (pattern) hoặc Ký hiệu (serial) không tồn tại hoặc không phù hợp',
    '29': 'Chứng thư số hết hạn',
    '58': 'Dữ liệu không hợp lệ (kiểm tra VATRate, số tiền, hoặc trường bắt buộc)',
}

SOAP12_METHODS = frozenset({
    'ImportAndPublishInv', 'ImportInv', 'ImportInvByPattern',
    'downloadInvPDFFkeyNoPay', 'downloadNewInvPDFFkey', 'getNewInvViewFkey',
    'getListInvPattern',
})

PORTAL_METHODS = frozenset({
    'downloadInvPDFFkeyNoPay', 'downloadNewInvPDFFkey', 'getInvView', 'getNewInvViewFkey',
})


def parse_soap_response(response_text, method_name):
    """Trích xâu kết quả từ SOAP body."""
    result_tag = f'{method_name}Result'
    pattern = rf'<{result_tag}>(.*?)</{result_tag}>'
    match = re.search(pattern, response_text, re.DOTALL)
    if match:
        return match.group(1).strip()
    pattern = rf'<{result_tag}><!\[CDATA\[(.*?)\]\]></{result_tag}>'
    match = re.search(pattern, response_text, re.DOTALL)
    if match:
        return match.group(1).strip()
    _logger.warning('Could not parse VNPT response for %s', method_name)
    return response_text


def parse_error(result):
    if not result:
        return 'Empty response from VNPT'
    if result.startswith('ERR:'):
        error_code = result.replace('ERR:', '').strip()
        error_code_num = error_code.split('-')[0].split(':')[0]
        error_msg = VNPT_ERROR_CODES.get(error_code_num, f'Mã lỗi không xác định: {error_code}')
        return f'[{error_code}] {error_msg}'
    return result


def parse_publish_result(result):
    """Parse chuỗi OK:pattern;serial-fkey_invNo,..."""
    if not result:
        return {'success': False, 'raw_result': result, 'error': 'empty'}
    if result.startswith('ERR:'):
        return {'success': False, 'raw_result': result, 'error': parse_error(result)}
    if result.startswith('OK:'):
        try:
            parts = result[3:].split('-')
            pattern_serial = parts[0]
            invoice_data = parts[1] if len(parts) > 1 else ''
            pattern, serial = pattern_serial.split(';')
            invoices = {}
            if invoice_data:
                for item in invoice_data.split(','):
                    if '_' in item:
                        fkey, inv_no = item.split('_', 1)
                        invoices[fkey] = inv_no
            return {
                'success': True,
                'pattern': pattern,
                'serial': serial,
                'invoices': invoices,
                'raw_result': result,
            }
        except Exception:
            return {'success': True, 'raw_result': result, 'invoices': {}}
    return {'success': False, 'raw_result': result}


def build_soap_envelope(cred, method_name, params):
    """cred: dict với các khóa giống trường trên l10n_vnpt_individual.config."""
    account = xml_escape(cred.get('employee_account') or '')
    acpass = xml_escape(cred.get('employee_password') or '')
    username = xml_escape(cred.get('service_username') or '')
    password = xml_escape(cred.get('service_password') or '')
    convert = '1' if cred.get('convert_tcvn3') else '0'
    template_code = cred.get('template_code') or ''
    serial_number = cred.get('serial_number') or ''
    pattern = xml_escape(params.get('pattern', template_code) or '')
    serial = xml_escape(params.get('serial', serial_number) or '')
    xml_inv_data = params.get('xmlInvData', '')

    if method_name == 'ImportAndPublishInv':
        return f'''<?xml version="1.0" encoding="utf-8"?>
<soap12:Envelope xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
               xmlns:xsd="http://www.w3.org/2001/XMLSchema"
               xmlns:soap12="http://www.w3.org/2003/05/soap-envelope">
  <soap12:Body>
    <ImportAndPublishInv xmlns="http://tempuri.org/">
      <Account>{account}</Account>
      <ACpass>{acpass}</ACpass>
      <username>{username}</username>
      <password>{password}</password>
      <xmlInvData><![CDATA[{xml_inv_data}]]></xmlInvData>
      <pattern>{pattern}</pattern>
      <serial>{serial}</serial>
      <convert>{convert}</convert>
    </ImportAndPublishInv>
  </soap12:Body>
</soap12:Envelope>'''

    if method_name == 'CancelInv':
        fkey = xml_escape(params.get('fkey', '') or '')
        reason = xml_escape(params.get('reason', '') or '')
        return f'''<?xml version="1.0" encoding="utf-8"?>
<soap:Envelope xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
               xmlns:xsd="http://www.w3.org/2001/XMLSchema"
               xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
  <soap:Body>
    <CancelInv xmlns="http://tempuri.org/">
      <Account>{account}</Account>
      <ACpass>{acpass}</ACpass>
      <username>{username}</username>
      <password>{password}</password>
      <pattern>{pattern}</pattern>
      <serial>{serial}</serial>
      <fkey>{fkey}</fkey>
      <reason>{reason}</reason>
    </CancelInv>
  </soap:Body>
</soap:Envelope>'''

    if method_name == 'downloadInvPDFFkeyNoPay':
        fkey = xml_escape(params.get('fkey', '') or '')
        return f'''<?xml version="1.0" encoding="utf-8"?>
<soap12:Envelope xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
               xmlns:xsd="http://www.w3.org/2001/XMLSchema"
               xmlns:soap12="http://www.w3.org/2003/05/soap-envelope">
  <soap12:Body>
    <downloadInvPDFFkeyNoPay xmlns="http://tempuri.org/">
      <userName>{username}</userName>
      <userPass>{password}</userPass>
      <fkey>{fkey}</fkey>
    </downloadInvPDFFkeyNoPay>
  </soap12:Body>
</soap12:Envelope>'''

    if method_name == 'getListInvPattern':
        return f'''<?xml version="1.0" encoding="utf-8"?>
<soap12:Envelope xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
               xmlns:xsd="http://www.w3.org/2001/XMLSchema"
               xmlns:soap12="http://www.w3.org/2003/05/soap-envelope">
  <soap12:Body>
    <getListInvPattern xmlns="http://tempuri.org/">
      <Account>{account}</Account>
      <ACpass>{acpass}</ACpass>
      <username>{username}</username>
      <password>{password}</password>
    </getListInvPattern>
  </soap12:Body>
</soap12:Envelope>'''

    raise ValueError(f'Unsupported VNPT API method: {method_name}')


def call_vnpt_api(cred, api_url, portal_url, method_name, params, timeout=60):
    """Gọi HTTP POST tới VNPT. cred + api_url từ bản ghi cấu hình."""
    soap_envelope = build_soap_envelope(cred, method_name, params)

    if method_name in SOAP12_METHODS:
        headers = {
            'Content-Type': f'application/soap+xml; charset=utf-8; action="http://tempuri.org/{method_name}"',
        }
    else:
        headers = {
            'Content-Type': 'text/xml; charset=utf-8',
            'SOAPAction': f'http://tempuri.org/{method_name}',
        }

    if method_name in ('downloadInvPDFFkeyNoPay', 'downloadNewInvPDFFkey'):
        headers['Accept-Encoding'] = 'gzip, deflate, br'

    if method_name in PORTAL_METHODS:
        url = portal_url or api_url.replace('PublishService', 'PortalService')
    else:
        url = api_url

    response = requests.post(
        url,
        data=soap_envelope.encode('utf-8'),
        headers=headers,
        timeout=timeout,
        verify=True,
        allow_redirects=False,
    )
    response.raise_for_status()
    return parse_soap_response(response.text, method_name)
