# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'POS FinViet',
    'version': '1.0',
    'category': 'Sales/Point of Sale',
    'sequence': 6,
    'summary': 'Tích hợp POS với cổng thanh toán FinViet',
    'description': """
Tích hợp thanh toán FinViet cho Point of Sale
=============================================

Module này cho phép khách hàng thanh toán đơn hàng thông qua cổng thanh toán FinViet.
Các tính năng:
* Thanh toán nhanh bằng thẻ tín dụng/ghi nợ hoặc QR code
* Hỗ trợ nhiều phương thức thanh toán
* Tích hợp với thiết bị POS terminal
    """,
    'data': [
        'views/pos_payment_method_views.xml',
    ],
    'depends': ['point_of_sale'],
    'installable': True,
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_finviet/static/**/*',
        ],
    },
    'license': 'LGPL-3',
}
