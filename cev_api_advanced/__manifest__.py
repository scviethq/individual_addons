# -*- coding: utf-8 -*-
{
    'name': 'CEV API Advanced - Advanced Authentication & Security',
    'version': '18.0.1.0.0',
    'category': 'API',
    'summary': 'Module nâng cấp với Refresh Token, API Key, Rate Limiting, Audit Logging',
    'description': """
CEV API Advanced
================

Module này nâng cấp từ JWT đơn giản lên giải pháp authentication và security nâng cao.

Tính năng nâng cấp:
-------------------
* Refresh Token Mechanism - Renew JWT token mà không cần đăng nhập lại
* API Key Authentication - Alternative authentication method
* Rate Limiting - Giới hạn số lượng requests per user/IP
* Audit Logging - Log tất cả API calls với thông tin chi tiết
* OAuth2 Authorization Code Flow - Flow đầy đủ với authorization code
* Token Rotation - Xoay token định kỳ để tăng security
* Multi-authentication Support - Hỗ trợ nhiều phương thức auth cùng lúc
* IP Whitelisting - Chỉ cho phép requests từ IP được phép
* Request Signing - Verify request signature để đảm bảo integrity

Yêu cầu:
--------
* base_rest
* base_rest_auth_jwt
* base_rest_auth_api_key
* auth_jwt
* auth_api_key
    """,
    'author': 'CEV',
    'depends': [
        'base',
        'base_rest',
        'base_rest_auth_jwt',
        'base_rest_auth_api_key',
        'base_rest_pydantic',
        'auth_jwt',
        'auth_api_key',
    ],
    'external_dependencies': {
        'python': ['pydantic>=2.0.0'],
    },
    'data': [
        'security/ir.model.access.csv',
        'data/ir_config_parameter.xml',
        'views/api_token_views.xml',
        'views/api_audit_log_views.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}

