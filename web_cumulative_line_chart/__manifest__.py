# -*- coding: utf-8 -*-
{
    'name': 'Web Cumulative Line Chart',
    'version': '18.0.1.0.0',
    'summary': 'Generic Client Action to display cumulative line chart for different models',
    'description': """
        This module provides a generic Client Action to display cumulative line chart
        that can be reused for different models.
        
        Features:
        - Generic: Not dependent on specific model
        - Field mapping through action context
        - Display one cumulative line chart for each group (dimension value)
        - Backend RPC method generic to get data
        - Frontend OWL component with Chart.js
        - Cumulative calculation performed on frontend
        
        Field mappings:
        - date_field: date field
        - group_field: field used for grouping (product, area, workcenter...)
        - group_label_field: field to display group name
        - demand_field: demand quantity
        - planned_field: planned quantity
    """,
    'author': 'CEV',
    'website': 'https://cev.com',
    'depends': ['web'],
    'category': 'Web',
    'license': 'LGPL-3',
    'assets': {
        'web.assets_backend': [
            # Chart.js library (if not already loaded by another module)
            ('include', 'web.chartjs_lib'),
            # Client Action components
            'web_cumulative_line_chart/static/src/components/cumulative_line_chart_action/cumulative_line_chart_action.xml',
            'web_cumulative_line_chart/static/src/components/cumulative_line_chart_action/cumulative_line_chart_action.js',
            'web_cumulative_line_chart/static/src/components/cumulative_line_chart_action/cumulative_line_chart_action.scss',
        ],
    },
    'data': [
        'views/cumulative_line_chart_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
