# -*- coding: utf-8 -*-
from odoo.tests.common import TransactionCase, tagged

from odoo.addons.l10n_vnpt_individual.models.vnpt_xml_tt78 import (
    build_tt78_invoice_xml,
    escape_xml,
    number_to_words_vn,
)


@tagged('post_install', '-at_install')
class TestVnptXmlTt78(TransactionCase):

    def test_escape_xml(self):
        self.assertEqual(escape_xml('A & B'), 'A &amp; B')

    def test_number_to_words_small(self):
        self.assertIn('đồng', number_to_words_vn(1000))

    def test_build_tt78_minimal(self):
        xml = build_tt78_invoice_xml(
            fkey='fkey1234567890123456',
            seller={
                'name': 'Cty ABC',
                'vat': '0123456789',
                'street': 'HN',
                'phone': '09',
                'email': '',
                'bank_name': '',
                'bank_account': '',
            },
            partner={
                'company_name': 'KH X',
                'person_name': '',
                'vat': '',
                'street': 'SG',
                'ref': 'KL',
                'phone': '',
                'email': '',
                'company_registry': '',
            },
            lines=[{
                'product_code': 'P1',
                'product_name': 'Hàng 1',
                'uom_name': 'Cái',
                'qty': 2,
                'price_unit': 100000.0,
                'is_free': False,
                'line_discount_pct': 0.0,
                'tax_rate': 10.0,
            }],
            order_discount_total=0.0,
        )
        self.assertIn('<DSHDon>', xml)
        self.assertIn('fkey1234567890123456', xml)
        self.assertIn('<TSuat>10</TSuat>', xml)
