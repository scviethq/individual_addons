from odoo import fields, models

class PosConfig(models.Model):
    _inherit = 'pos.config'

    numpad_button_1 = fields.Float(string='Numpad Button 1', default=10000, help="Value for the first fast payment button")
    numpad_button_2 = fields.Float(string='Numpad Button 2', default=20000, help="Value for the second fast payment button")
    numpad_button_3 = fields.Float(string='Numpad Button 3', default=50000, help="Value for the third fast payment button")
