# -*- coding: utf-8 -*-
{
    'name': 'CEV Gantt Scheduler Widget',
    'version': '18.0.1.0.0',
    'category': 'Tools',
    'summary': 'Gantt Chart Widget for JSON Data Display',
    'description': """
        Gantt Chart Widget for displaying JSON schedule data
        - Display tasks from JSON field
        - Group tasks by resource
        - Drag and drop functionality
        - Dependencies visualization
        - Interactive timeline
    """,
    'author': 'CEV',
    'website': 'https://www.cev.com',
    'depends': [
        'base',
        'web',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/demo_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'cev_gantt_scheduler/static/src/js/gantt_field_widget.js',
            'cev_gantt_scheduler/static/src/css/gantt_widget.css',
        ],
    },
    'installable': True,
    'auto_install': False,
    'application': False,
    'license': 'LGPL-3',
}
