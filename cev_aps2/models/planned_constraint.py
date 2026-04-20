from odoo import models, fields, api, _


class MrpPlannedConstraint(models.Model):
    _name = 'mrp.planned.constraint'
    _description = 'Planned Constraint'

    name = fields.Text(string="Description", required=True)
    type = fields.Selection([
        ('optimize', 'Optimize'),
        ('deadline', 'Deadline'),
        ('overlaps', 'Overlaps'),
        ('duration', 'Duration'),
        ('gap', 'Gap'),
        ('sequence', 'Sequence')], string="Type", required=True)
    formula = fields.Text(string="Formula")
    # mrp_area_id = fields.Many2one('mrp.area', 'Scenario', check_company=True, readonly=True, index='btree')