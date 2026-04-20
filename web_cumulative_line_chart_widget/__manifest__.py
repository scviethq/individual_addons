# -*- coding: utf-8 -*-
{
    'name': 'Web Cumulative Line Chart Widget',
    'version': '18.0.1.0.0',
    'summary': 'Widget để hiển thị biểu đồ đường tích lũy theo dõi tiến độ lập lịch sản xuất',
    'description': """
        Module này cung cấp widget "cumulative_line_chart" để hiển thị biểu đồ đường tích lũy
        theo dõi tiến độ lập lịch sản xuất.
        
        Tính năng:
        - Hiển thị 2 đường tích lũy: order_qty và scheduled_qty
        - Dữ liệu được gom theo ngày (date)
        - Tất cả product_id được cộng gộp chung
        - Tự động cập nhật khi record thay đổi
        - Sử dụng Chart.js (thư viện chart tiêu chuẩn của Odoo)
        - Tính cumulative được thực hiện ở frontend
    """,
    'author': 'CEV',
    'website': 'https://cev.com',
    'depends': ['web'],
    'category': 'Web',
    'license': 'LGPL-3',
    'assets': {
        'web.assets_backend': [
            # Chart.js library (nếu chưa được load bởi module khác)
            ('include', 'web.chartjs_lib'),
            # Widget components
            'web_cumulative_line_chart_widget/static/src/components/cumulative_line_chart/cumulative_line_chart.xml',
            'web_cumulative_line_chart_widget/static/src/components/cumulative_line_chart/cumulative_line_chart.js',
            'web_cumulative_line_chart_widget/static/src/components/cumulative_line_chart/cumulative_line_chart.scss',
        ],
    },
    'data': [
        'security/ir.model.access.csv',
        'views/demo_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}

