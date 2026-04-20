from odoo import models, fields, api, _

class NoSolutionWizard(models.TransientModel):
    _name = 'no.solution.wizard'
    _description = 'No Solution Wizard'

    mrp_area_id = fields.Many2one('mrp.area', string='Scenario')
    message = fields.Text(
        string='Message', readonly=True,
        default='No feasible solution found. Do you want to re compute with smaller planned order?')
    recompute_percent = fields.Float(string='Recompute Percent', default=75.0, help='Recompute Percent of Mrp planned orders')

    def action_close(self):
        return {'type': 'ir.actions.act_window_close'}
    
    def action_recompute(self):
        self.mrp_area_id.action_schedule(recompute_percent=self.recompute_percent)
        return {'type': 'ir.actions.act_window_close'}