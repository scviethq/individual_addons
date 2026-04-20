# -*- coding: utf-8 -*-
from unittest.mock import patch

from odoo import Command
from odoo.tests.common import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged('post_install', '-at_install')
class TestAccountMoveVnpt(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.country_vn = cls.env.ref('base.vn')
        cls.company_data['company'].write({'country_id': cls.country_vn.id})

    def test_vnpt_build_xml_from_invoice(self):
        config = self.env['l10n_vnpt_individual.config'].create({
            'name': 'Test VNPT',
            'company_id': self.company_data['company'].id,
            'api_url': 'https://demo.example/PublishService.asmx',
            'service_username': 'u',
            'service_password': 'p',
            'employee_account': 'a',
            'employee_password': 'b',
            'tax_code': '0312345678',
            'seller_name': 'Cty Test',
            'seller_address': 'Hà Nội',
            'template_code': '1/001',
            'serial_number': 'C25TAA',
        })
        partner = self.partner_a
        partner.write({'country_id': self.country_vn.id, 'vat': '0987654321'})

        invoice = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': partner.id,
            'invoice_date': '2025-01-15',
            'invoice_line_ids': [
                Command.create({
                    'product_id': self.product_a.id,
                    'quantity': 1,
                    'price_unit': 100000,
                    'tax_ids': [Command.set(self.company_data['default_tax_sale'].ids)],
                }),
            ],
            'vnpt_indv_config_id': config.id,
        })
        invoice.action_post()
        fkey = 'testfkey000000000001'
        xml = invoice._vnpt_indv_build_xml(fkey)
        self.assertIn(fkey, xml)
        self.assertIn('Cty Test', xml)

    @patch('odoo.addons.l10n_vnpt_individual.models.vnpt_config.L10nVnptIndividualConfig._call_vnpt_api')
    def test_vnpt_send_mock(self, mock_call):
        mock_call.return_value = 'OK:1/001;C25TAA-abc123_0000001'
        config = self.env['l10n_vnpt_individual.config'].create({
            'name': 'Mock VNPT',
            'company_id': self.company_data['company'].id,
            'api_url': 'https://demo.example/PublishService.asmx',
            'service_username': 'u',
            'service_password': 'p',
            'employee_account': 'a',
            'employee_password': 'b',
            'tax_code': '0312345678',
            'seller_name': 'Cty Mock',
            'seller_address': 'HN',
            'template_code': '1/001',
            'serial_number': 'C25TAA',
        })
        partner = self.partner_a
        invoice = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': partner.id,
            'invoice_line_ids': [
                Command.create({
                    'product_id': self.product_a.id,
                    'quantity': 1,
                    'price_unit': 50000,
                    'tax_ids': [Command.set(self.company_data['default_tax_sale'].ids)],
                }),
            ],
            'vnpt_indv_config_id': config.id,
        })
        invoice.action_post()
        invoice._vnpt_indv_send_to_vnpt(fetch_pdf=False)
        self.assertEqual(invoice.vnpt_indv_state, 'sent')
        mock_call.assert_called()
