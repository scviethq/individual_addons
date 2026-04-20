# -*- coding: utf-8 -*-
from unittest.mock import patch

from odoo.tests.common import TransactionCase, tagged

from odoo.addons.l10n_vnpt_individual.models import vnpt_soap


@tagged('post_install', '-at_install')
class TestVnptSoapHelpers(TransactionCase):

    def test_parse_soap_response_plain(self):
        xml = '''<?xml version="1.0"?><Envelope><Body><ImportAndPublishInvResponse>
        <ImportAndPublishInvResult>OK:1/001;C25TAA-fkey123_0000123</ImportAndPublishInvResult>
        </ImportAndPublishInvResponse></Body></Envelope>'''
        out = vnpt_soap.parse_soap_response(xml, 'ImportAndPublishInv')
        self.assertTrue(out.startswith('OK:'))

    def test_parse_publish_result_ok(self):
        res = vnpt_soap.parse_publish_result('OK:1/001;C25TAA-abc_001')
        self.assertTrue(res['success'])
        self.assertEqual(res['invoices'].get('abc'), '001')

    def test_parse_error_code(self):
        msg = vnpt_soap.parse_error('ERR:7')
        self.assertIn('7', msg)

    def test_build_soap_envelope_import_and_publish(self):
        cred = {
            'employee_account': 'acc',
            'employee_password': 'pw1',
            'service_username': 'svc',
            'service_password': 'pw2',
            'template_code': '1/001',
            'serial_number': 'C25TAA',
            'convert_tcvn3': False,
        }
        body = vnpt_soap.build_soap_envelope(cred, 'ImportAndPublishInv', {
            'xmlInvData': '<DSHDon/>',
            'pattern': '1/001',
            'serial': 'C25TAA',
        })
        self.assertIn('ImportAndPublishInv', body)
        self.assertIn('<![CDATA[<DSHDon/>]]>', body)

    @patch('odoo.addons.l10n_vnpt_individual.models.vnpt_soap.requests.post')
    def test_call_vnpt_api_mock(self, mock_post):
        mock_post.return_value.status_code = 200
        mock_post.return_value.text = (
            '<?xml version="1.0"?><r><getListInvPatternResult>1/001;C25TAA</getListInvPatternResult></r>'
        )
        mock_post.return_value.raise_for_status = lambda: None
        cred = {
            'employee_account': 'a',
            'employee_password': 'b',
            'service_username': 'u',
            'service_password': 'p',
            'template_code': '1/001',
            'serial_number': 'C25TAA',
            'convert_tcvn3': False,
        }
        out = vnpt_soap.call_vnpt_api(
            cred,
            'https://example.com/PublishService.asmx',
            '',
            'getListInvPattern',
            {},
        )
        self.assertIn('1/001', out)
        mock_post.assert_called_once()
