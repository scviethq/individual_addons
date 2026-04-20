{
    'name': 'POS Payment Custom Numpad',
    'version': '1.0',
    'category': 'Sales/Point of Sale',
    'summary': """Modify Point of Sale Payment Screen Numpad to replace default +10, +20 and +50 buttons with values +10000, +20000 and +50000
                 keywords: numpad|fast payment|custom numpad|high denomination""",
    'description': """
        This module overrides the default numpad behavior in the Point of Sale payment screen.
        It replaces the default +10, +20, and +50 buttons with +10000, +20000, and +50000.
        Useful for currencies with large denominations.
    """,
    'author': 'Dustin Mimbela',
    'depends': ['point_of_sale'],
    'data': [
        'views/res_config_settings_views.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_custom_numpad/static/src/app/**/*',
        ],
    },
    'installable': True,
    'application': False,
    'images': ['static/description/2.png'],
    'license': 'LGPL-3',
}
