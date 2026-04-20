# -*- coding: utf-8 -*-
{
    'name': 'VNPT E-Invoice (Individual)',
    'version': '18.0.1.0.0',
    'category': 'Accounting/Localizations',
    'summary': 'Tích hợp hóa đơn điện tử VNPT (SOAP) — phiên bản độc lập cho thư mục individual',
    'description': """
VNPT E-Invoice — module độc lập
================================

Module kết nối Odoo 18 với dịch vụ hóa đơn điện tử VNPT qua Web Service (SOAP).

Tính năng:
----------
* Cấu hình URL PublishService / PortalService, tài khoản Service & Employee
* Phát hành hóa đơn (ImportAndPublishInv), tải PDF (downloadInvPDFFkeyNoPay)
* Hủy hóa đơn (CancelInv)
* Định dạng XML TT78 (Thông tư 78)
* Kiểm tra kết nối (getListInvPattern hoặc probe ImportAndPublishInv)

Không phụ thuộc NetSuite. Xem README.rst để biết chi tiết cài đặt và API.
    """,
    'author': 'CEV',
    'license': 'LGPL-3',
    'depends': [
        'l10n_vn',
        'account',
    ],
    'external_dependencies': {
        'python': ['requests'],
    },
    'data': [
        'security/ir.model.access.csv',
        'views/vnpt_config_views.xml',
        'views/account_move_views.xml',
        'views/res_config_settings_views.xml',
    ],
    'installable': True,
    'application': False,
}
