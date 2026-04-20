{
    'name': 'CEV Advanced Production Scheduling',
    'version': '18.0.1.0.0',
    'summary': 'Quản lý lịch sản xuất nâng cao',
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
    'website': 'https://cev.com',
    'depends': [
        'base', 'resource', 'web', 'mail', 'base_rest', 'base_rest_pydantic', 'hr_skills'
    ],
    'data': [
        'security/cev_aps_security.xml',
        'security/ir.model.access.csv',
        'views/cev_aps_resource_views.xml',
        'views/cev_aps_task_views.xml',
        'views/cev_aps_schedule_views.xml',
        'views/cev_aps_rule_views.xml',
        'views/cev_aps_template_views.xml',
        'views/cev_aps_session_views.xml',
        'views/cev_aps_algorithm_views.xml',
        'views/cev_aps_menus.xml',
        'views/cev_aps_import_views.xml',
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