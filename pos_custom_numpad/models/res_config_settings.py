from odoo import fields, models

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    pos_numpad_button_1 = fields.Float(related='pos_config_id.numpad_button_1', readonly=False, help="First fast payment button value on numpad")
    pos_numpad_button_2 = fields.Float(related='pos_config_id.numpad_button_2', readonly=False, help="Second fast payment button value on numpad")
    pos_numpad_button_3 = fields.Float(related='pos_config_id.numpad_button_3', readonly=False, help="Third fast payment button value on numpad")
