{
    'name': 'CEV Schedule planned order',
    'version': '18.0.1.0.0',
    'summary': 'Schedule planned order from multiple schedule',
    'description': """
        Module quản lý lịch sản xuất nâng cao với các tính năng:
        - Quản lý tài nguyên (máy móc, công cụ, nhân lực)
        - Quản lý công việc và phân loại
        - Lập lịch sản xuất tự động
        - Quy tắc và ràng buộc linh hoạt
        - Hỗ trợ import/export dữ liệu
        - API tích hợp
    """,
    'category': 'Manufacturing',
    'author': 'CEV',
    'website': 'https://suitecloud.com.vn',
    'depends': [
        'mrp_multi_level_estimate'
    ],
    'data': [
        # 'security/cev_aps_security.xml',
        # 'security/ir.model.access.csv',
        'views/mrp_area.xml',
        # 'data/rest.xml',
    ],
    'assets': {
        'web.assets_backend': [
            # 'cev_aps/static/src/js/**/*',
            # 'cev_aps/static/src/css/**/*',
        ],
    },
    'application': True,
    'installable': True,
    'auto_install': False,
    'license': 'LGPL-3',
} 