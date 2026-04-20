{
    'name': 'MRP Rough Cut Capacity Planning',
    'version': '18.0.1.0.0',
    'summary': 'Rough-Cut Capacity Planning (RCCP) Dashboard',
    'description': """
        Module RCCP Dashboard với các tính năng:
        - Lấy dữ liệu nhu cầu từ API ngoài
        - Tính toán công suất thô dựa trên Work Centers và BoMs
        - Dashboard trực quan với biểu đồ và bảng dữ liệu
        - Hỗ trợ phân tích theo tuần/tháng
    """,
    'category': 'Manufacturing',
    'author': 'CEV',
    'website': 'https://suitecloud.com.vn',
    'depends': [
        'mrp',
        'stock',
        'web',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/rccp_analysis_views.xml',
        'views/rccp_dashboard_action.xml',
    ],
    'assets': {
        'web.assets_backend': [
            ('include', 'web.chartjs_lib'),
            'mrp_rough_cut_capacity/static/src/js/dashboard.js',
            'mrp_rough_cut_capacity/static/src/xml/dashboard.xml',
            'mrp_rough_cut_capacity/static/src/scss/dashboard.scss',
        ],
    },
    'application': True,
    'installable': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
