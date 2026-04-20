from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import timedelta

class CevMrpPlannedOperation(models.Model):
    _name = 'cev.mrp.planned.operation'
    _description = 'Planned Operation'
    _order = 'sequence, leave_id, date_start, id'

    name = fields.Char(
        'Planned Operation', required=True)
    # sequence = fields.Integer("Sequence", default=_default_sequence)
    # barcode = fields.Char(compute='_compute_barcode', store=True)
    workcenter_id = fields.Many2one(
        'mrp.workcenter', 'Work Center', required=True,
        group_expand='_read_group_workcenter_id', check_company=True)
    planned_order_id = fields.Many2one('mrp.planned.order', 'Planned Order', required=True, check_company=True, readonly=True, index='btree')
    # scenario_id = fields.Many2one('mr.area', 'Scenario', related='planned_order_id.scenario_id')
    company_id = fields.Many2one(related='planned_order_id.company_id')
    employee_assigned_ids = fields.Many2many(
        'hr.employee', 'mrp_planned_operation_employee_assigned',
        'planned_operation_id', 'employee_id', string='Assigned', copy=False)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('planned', 'Planned'),
        ('deployed', 'Deployed')], 
        string='Status', default='draft', copy=False, readonly=True, recursive=True, index=True)
    date_start = fields.Datetime('Start',copy=False)
    date_finished = fields.Datetime(copy=False)
    duration = fields.Float('Real Duration', store=True, copy=False)
    blocked_by_ids = fields.Many2many(
        'cev.mrp.planned.operation', relation="cev_mrp_planned_operation_dependencies_rel",
        column1="planned_operation_id", column2="blocked_by_id", string="Blocked By",
        domain="[('id', '!=', id)]", copy=False)
    needed_by_ids = fields.Many2many(
        'cev.mrp.planned.operation', relation="cev_mrp_planned_operation_dependencies_rel",
        column1="blocked_by_id", column2="planned_operation_id", string="Needed By",
        domain="[('id', '!=', id)]", copy=False)
    operation_id = fields.Many2one(
        'mrp.routing.workcenter', 'Operation', check_company=True)