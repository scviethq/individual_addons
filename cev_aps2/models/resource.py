# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from random import randint

class MrpResourceGroup(models.Model):
    _name = 'mrp.resource.group'

    def _get_default_color(self):
        return randint(1, 11)

    active = fields.Boolean('Active', default=True)
    name = fields.Char('Name', required=True, translate=True)
    color = fields.Integer("Color", default=_get_default_color)
    resource_ids = fields.Many2many(
        'resource.resource',
        'resource_group_rel', 'group_id', 'resource_id',
        domain="[]",
        context={'active_test': False},
        string='Resources')


class Resource(models.Model):
    _inherit = 'resource.resource'

    group_ids = fields.Many2many('mrp.resource.group', 'resource_group_rel', 'resource_id', 'group_id', 'MRP Group')

    def _get_entity_infor(self):
        #Todo : simple
        self.ensure_one()
        if self.resource_type == 'material':
            woc = self.env['mrp.workcenter'].search([('resource_id', '=', self.id)])
            return {'costs_hour': woc.costs_hour or 0}
        return {}
