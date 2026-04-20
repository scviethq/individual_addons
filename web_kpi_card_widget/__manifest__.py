{
    'name': 'Web KPI Card Widget',
    'version': '18.0.1.0.0',
    'summary': 'Widget to display numeric data as professional KPI statistic cards',
    'description': """
        This module provides the "kpi_card" widget to display numeric fields 
        (float, integer, monetary) as beautiful and professional KPI statistic cards.
        
        Features:
        - Display numeric values with appropriate formatting (currency, float, integer)
        - Customize colors, icons and labels through options
        - Responsive design with Bootstrap 5
        - Beautiful hover effects
    """,
    'author': 'CEV',
    'website': 'https://cev.com',
    'depends': ['web'],
    'category': 'Web',
    'license': 'LGPL-3',
    'assets': {
        'web.assets_backend': [
            'web_kpi_card_widget/static/src/components/kpi_card/kpi_card.xml',
            'web_kpi_card_widget/static/src/components/kpi_card/kpi_card.js',
            'web_kpi_card_widget/static/src/components/kpi_card/kpi_card.scss',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}

