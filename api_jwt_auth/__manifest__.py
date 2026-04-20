# -*- coding: utf-8 -*-
{
    'name': 'API JWT Authentication',
    'version': '18.0.1.0.0',
    'category': 'API',
    'summary': 'Hệ thống xác thực API key và JWT cho Odoo API endpoints',
    'description': """
API JWT Authentication Module
=============================

Module này cung cấp hệ thống xác thực API key và JWT (JSON Web Tokens) cho các API endpoints.

Tính năng chính:
----------------
* Quản lý cặp Public/Secret API keys cho từng user
* Hash secret key an toàn bằng bcrypt hoặc werkzeug.security
* Endpoint đổi API keys lấy JWT access token (thời hạn ngắn)
* Refresh Token mechanism - Lấy JWT mới mà không cần gửi lại API keys
* JWT authentication middleware/decorator cho các API endpoints
* Demo CRUD API với res.partner (Create, Read, Update, Delete)
* Giao diện quản lý API keys trong Odoo
* Bảo mật: Không hiển thị secret key sau khi tạo

Yêu cầu:
--------
* pyjwt: pip install pyjwt
* bcrypt (tùy chọn): pip install bcrypt
    """,
    'author': 'CEV',
    'depends': [
        'base',
        'mail',
    ],
    'external_dependencies': {
        'python': ['pyjwt>=2.0.0'],
    },
    'data': [
        'security/ir.model.access.csv',
        'views/api_key_views.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
