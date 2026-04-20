from odoo import models, fields, api

class ResourceResource(models.Model):
    _inherit = "resource.resource"

    skill_id = fields.Many2one(comodel_name='hr.skill', string="skill")
    cost_per_hour = fields.Float(string='Cost per hour', tracking=True)
    setup_time = fields.Integer(string='Setup time', tracking=True)
    capacity = fields.Float(string='Capacity', compute='_compute_capacity', store=True, readonly=False)
    processing_speed = fields.Float(string='Processing speed', tracking=True)
    item_capacity_ids = fields.One2many('cev.aps.item.capacity', 'resource_id', string='Item Efficiencies')