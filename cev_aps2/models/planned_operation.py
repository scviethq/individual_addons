from odoo import models, fields, api, _
from odoo.osv import expression
from datetime import timedelta, datetime, date
from collections import defaultdict
from odoo.addons.resource.models.utils import Intervals, sum_intervals
import pytz


class MrpPlannedOperation(models.Model):
    _name = 'mrp.planned.operation'
    _description = 'Planned Operation'
    _order = 'date_start, id'

    locked_keys = fields.Text(string="Locked Fields")
    name = fields.Char('Planned Operation', required=True)
    workcenter_id = fields.Many2one('mrp.workcenter', 'Work Center', check_company=True)
    resource_id = fields.Many2one(
        'resource.resource', string='Resource',
        domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]",
        group_expand='_group_expand_resource_id',
        store=True,
        context={'active_test': False},
    )
    resource_code = fields.Text(string="Resource Code")
    resource_name = fields.Text(string="Resource Name")
    planned_order_id = fields.Many2one(
        'mrp.planned.order', 'Planned Order', required=True,
        check_company=True, readonly=True, index='btree', ondelete="cascade",)
    mrp_area_id = fields.Many2one('mrp.area', 'Scenario', required=True, check_company=True, readonly=True, index='btree')
    company_id = fields.Many2one(related='planned_order_id.company_id')
    employee_assigned_ids = fields.Many2many(
        'hr.employee', 'mrp_planned_operation_employee_assigned',
        'planned_operation_id', 'employee_id', string='Assigned', copy=False)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('planned', 'Planned'),
        ('deployed', 'Deployed')],
        string='Status', default='draft', copy=False, readonly=True, recursive=True, index=True)
    release_date = fields.Datetime('Order Release Time', compute="_compute_operation_datetime", store=True)
    due_date = fields.Datetime('Order Due Date', compute="_compute_operation_datetime", store=True)
    date_start = fields.Datetime('Start',copy=False)
    date_finished = fields.Datetime(copy=False)
    start_datetime = fields.Datetime('Start', related="date_start")
    end_datetime = fields.Datetime('End', related="date_finished")
    duration = fields.Float('Real Duration (min)', store=True, copy=False)
    mrp_qty = fields.Float(string="Quantity", store=True)
    blocked_by_ids = fields.Many2many(
        'mrp.planned.operation', relation="mrp_planned_operation_dependencies_rel",
        column1="planned_operation_id", column2="blocked_by_id", string="Blocked By",
        domain="[('id', '!=', id)]", copy=False)
    needed_by_ids = fields.Many2many(
        'mrp.planned.operation', relation="mrp_planned_operation_dependencies_rel",
        column1="blocked_by_id", column2="planned_operation_id", string="Needed By",
        domain="[('id', '!=', id)]", copy=False)
    operation_id = fields.Many2one(
        'mrp.routing.workcenter', 'Operation', check_company=True, readonly=True)
    origin = fields.Char(string="Origin", related="planned_order_id.origin", store=True, copy="False")
    bom_id = fields.Many2one('mrp.bom', related='operation_id.bom_id', string="Product")
    allocated_hours = fields.Float("Allocated Time (Hours)", compute='_compute_allocated_hours', store=True)
    allocated_percentage = fields.Float("Percent %", default=100,
                                        compute='_compute_allocated_percentage', store=True)
    work_hours = fields.Float("Work Hours", compute='_compute_work_hours', store=True)
    color = fields.Integer(string="Color", compute="_compute_color", store=True)

    # @api.depends(lambda self: self._display_name_fields())
    @api.depends('name', 'mrp_qty')
    def _compute_display_name(self):
        show_qty_context = self.env.context.get('show_qty', False)
        for op in self:
            op.display_name = show_qty_context and f"Qty:{op.mrp_qty} {op.name}" or op.name

    @api.depends('planned_order_id', 'planned_order_id.due_date', 'planned_order_id.order_release_date')
    def _compute_operation_datetime(self):
        for op in self:
            op.release_date = op.planned_order_id and fields.Datetime.to_datetime(op.planned_order_id.order_release_date) or False
            op.due_date = op.planned_order_id and fields.Datetime.to_datetime(op.planned_order_id.due_date) or False

    @api.depends('needed_by_ids', 'needed_by_ids.color')
    def _compute_color(self):
        for rec in self:
            if rec.needed_by_ids:
                needed_colors = rec.needed_by_ids.mapped('color')
                rec.color = needed_colors and needed_colors[0] or rec.id
            else:
                rec.color = rec.id

    @api.depends(
        'date_start', 'date_finished', 'resource_id.calendar_id.flexible_hours',
        'company_id.resource_calendar_id', 'allocated_percentage')
    def _compute_allocated_hours(self):
        for rec in self:
            rec.allocated_hours = rec.date_finished and rec.date_start and (rec.date_finished - rec.date_start).total_seconds()/3600 or 0

    @api.depends('planned_order_id', 'planned_order_id.mrp_qty')
    def _compute_mrp_qty(self):
        for rec in self:
            rec.mrp_qty = rec.planned_order_id.mrp_qty

    @api.depends('date_start', 'date_finished', 'resource_id', 'company_id')
    def _compute_work_hours(self):
        for record in self:
            if record.date_start and record.date_finished:
                if record.resource_id and record.resource_id.calendar_id:
                    work_hours = record.resource_id.calendar_id.get_work_hours_count(record.date_start,record.date_finished) 
                else:
                    work_hours = record.company_id.resource_calendar_id.get_work_hours_count(record.date_start,record.date_finished)
                record.work_hours = work_hours
            else:
                record.work_hours = 0

    @api.depends('allocated_hours', 'date_start', 'date_finished')
    def _compute_allocated_percentage(self):
        # [TW:Cyclic dependency] allocated_hours,allocated_percentage
        # As allocated_hours and allocated percentage have some common dependencies, and are dependant one from another, we have to make sure
        # they are computed in the right order to get rid of undeterministic computation.
        #
        # Allocated percentage must only be recomputed if allocated_hours has been modified by the user and not in any other cases.
        # If allocated hours have to be recomputed, the allocated percentage have to keep its current value.
        # Hence, we stop the computation of allocated percentage if allocated hours have to be recomputed.
        allocated_hours_field = self._fields['allocated_hours']
        slots = self.filtered(lambda slot: not self.env.is_to_compute(allocated_hours_field, slot) and slot.start_datetime and slot.end_datetime and slot.start_datetime != slot.end_datetime)
        if not slots:
            return
        # if there are at least one slot having start or end date, call the _get_valid_work_intervals
        # start_utc = pytz.utc.localize(min(slots.mapped('start_datetime')))
        # end_utc = pytz.utc.localize(max(slots.mapped('end_datetime')))
        # start_date = fields.Datetime.context_timestamp(self.mrp_area_id, fields.Datetime.to_datetime(self.start_date))
        # end_date = fields.Datetime.context_timestamp(self.mrp_area_id, fields.Datetime.to_datetime(self.end_date))
        start_utc = pytz.utc.localize(fields.Datetime.to_datetime(min(slots.mapped('mrp_area_id.start_date'))))
        end_utc = pytz.utc.localize(fields.Datetime.to_datetime(max(slots.mapped('mrp_area_id.end_date'))))
        resource_work_intervals, calendar_work_intervals = slots.resource_id \
            .filtered('calendar_id') \
            ._get_valid_work_intervals(start_utc, end_utc, calendars=slots.company_id.resource_calendar_id)
        for slot in slots:
            if (not slot.resource_id) or (slot.resource_id and slot.resource_id._is_flexible()):
                slot.allocated_percentage = 0
            else:
                # work_hours = slot._get_working_hours_over_period(start_utc, end_utc, resource_work_intervals, calendar_work_intervals)
                work_hours = slot.resource_id.calendar_id.get_work_hours_count(start_utc, end_utc) or 88
                allocated_hours = slot.date_finished and slot.date_start and (slot.date_finished - slot.date_start).total_seconds()/3600 or 0
                slot.allocated_percentage = 100 * allocated_hours / work_hours if work_hours else 100
    def _get_duration_over_period(self, start_utc, stop_utc, work_intervals, calendar_intervals, has_allocated_hours=True):
        assert start_utc.tzinfo and stop_utc.tzinfo
        self.ensure_one()
        start, stop = start_utc.replace(tzinfo=None), stop_utc.replace(tzinfo=None)
        if has_allocated_hours and self.date_start >= start and self.date_finished <= stop:
            return self.allocated_hours
        # if the slot goes over the gantt period, compute the duration only within the gantt period
        ratio = self.allocated_percentage / 100.0
        working_hours = self._get_working_hours_over_period(start_utc, stop_utc, work_intervals, calendar_intervals)
        return working_hours * ratio

    def _get_working_hours_over_period(self, start_utc, end_utc, work_intervals, calendar_intervals):
        """
        Compute the total work hours of the slot based on its work intervals or its working calendar.
        The following are the different cases:
        1) If the assigned resource has a fully flexible contract, we return the difference in the time interval.
        2) If the assigned resource has a flexible hour contract, we ignore the work intervals and the `hours_per_day`
           will be used to calculate the per day maximum hours.
        3) If the slot is an open shift, take the `hours_per_day` of the company's calendar to calculate the working hours.
           this allows the creation of open slots outside the company's calendar attendance (such as weekends).
        4) If the resource is assigned and has fixed working hours, compute the work hours based on its work intervals.
        """

        start = max(start_utc, pytz.utc.localize(self.date_start))
        end = min(end_utc, pytz.utc.localize(self.date_finished))
        slot_interval = Intervals([(
            start, end, self.env['resource.calendar.attendance']
        )])
        period = self.date_finished - self.date_start
        slot_duration = period.total_seconds() / 3600
        # For flexible hours, if the resource's calendar is in calendar_intervals, use it to calculate the working hours
        if self.resource_id:
            if self.resource_id._is_fully_flexible():
                # If the resource is fully flexible hours, we return the whole slot interval
                return round(sum_intervals(slot_interval), 2)
            elif self.resource_id._is_flexible() and self.resource_id.calendar_id.id in calendar_intervals:
                # Otherwise we take into account the `hours_per_day` of the flexible calendar
                max_hours_per_day = self.resource_id.calendar_id.hours_per_day
                max_duration = (period.days + (1 if period.seconds else 0)) * max_hours_per_day
                return round(min(slot_duration, max_duration), 2)

        # For open shift, take the `hours_per_day` of the company's default calendar
        if not self.resource_id: #allocation_type
            max_hours_per_day = self.company_id.resource_calendar_id.hours_per_day
            max_duration = (period.days + (1 if period.seconds else 0)) * max_hours_per_day
            return round(min(slot_duration, max_duration), 2)

        # Resource with fixed working hours, else we refer to the company's calendar
        working_intervals = work_intervals[self.resource_id.id] \
            if self.resource_id \
            else calendar_intervals[self.company_id.resource_calendar_id.id]
        return round(sum_intervals(slot_interval & working_intervals), 2)

    def _expand_domain_dates(self, domain):
        filters = []
        for dom in domain:
            if len(dom) == 3 and dom[0] == 'date_start' and dom[1] == '<':
                max_date = dom[2] if dom[2] else datetime.now()
                max_date = max_date if isinstance(max_date, date) else datetime.strptime(max_date, '%Y-%m-%d %H:%M:%S')
                max_date = max_date + timedelta(days=7)
                filters.append((dom[0], dom[1], max_date))
            elif len(dom) == 3 and dom[0] == 'date_finish' and dom[1] == '>':
                min_date = dom[2] if dom[2] else datetime.now()
                min_date = min_date if isinstance(min_date, date) else datetime.strptime(min_date, '%Y-%m-%d %H:%M:%S')
                min_date = min_date - timedelta(days=7)
                filters.append((dom[0], dom[1], min_date))
            else:
                filters.append(dom)
        return filters

    def _group_expand_resource_id(self, resources, domain):
        dom_tuples = [(dom[0], dom[1]) for dom in domain if isinstance(dom, (tuple, list)) and len(dom) == 3]
        resource_ids = self.env.context.get('filter_resource_ids', False)
        if resource_ids:
            return self.env['resource.resource'].search([('id', 'in', resource_ids)])
        if self.env.context.get('planning_expand_resource') and ('date_start', '<') in dom_tuples and ('date_finished', '>') in dom_tuples:
            # Search on the roles and resources
            search_on_role_domain = []
            search_on_ressource_domain = []
            if ('role_id', '=') in dom_tuples or ('role_id', 'ilike') in dom_tuples or ('role_id', 'in') in dom_tuples:
                role_search_domain = self._expand_domain_m2o_groupby(domain, 'role_id')
                role_ids = self.env["planning.role"].search(role_search_domain).ids
                search_on_role_domain = [('role_ids', 'in', role_ids)]
            if ('resource_id', '=') in dom_tuples or ('resource_id', 'ilike') in dom_tuples or ('resource_id', 'in') in dom_tuples:
                search_on_ressource_domain = self._expand_domain_m2o_groupby(domain, 'resource_id')
            # Search on the slots
            filters = self._expand_domain_dates(domain)
            resources = self.env['mrp.planned.operation'].search(filters).mapped('resource_id')
            search_on_expanded_dates = [('id', 'in', resources.ids)]
            # Merge the search domains
            if search_on_role_domain or search_on_ressource_domain:
                search_domain = expression.AND([search_on_role_domain, search_on_ressource_domain])
                return self.env["resource.resource"].search(expression.OR([search_domain, search_on_expanded_dates]))
            return self.env["resource.resource"].search(search_on_expanded_dates)
        return resources

    @api.model
    def gantt_resource_work_interval(self, slot_ids):
        """ Returns the work intervals of the resources corresponding to the provided slots

            This method is used in a rpc call

        :param slot_ids: The slots the work intervals have to be returned for.
        :return: list of dicts { resource_id: [Intervals] } and { resource_id: flexible_hours }.
        """
        # Get the oldest start date and latest end date from the slots.
        domain = [("id", "in", slot_ids)]
        read_group_fields = ["start_datetime:min", "end_datetime:max", "resource_id:recordset", "__count"]
        planning_slot_read_group = self.env["mrp.planned.operation"]._read_group(domain, [], read_group_fields)
        start_datetime, end_datetime, resources, count = planning_slot_read_group[0]
        if not count:
            return [{}]

        # Get default start/end datetime if any.
        default_start_datetime = (
                fields.Datetime.to_datetime(self._context.get('default_start_datetime')) or datetime.min).replace(
            tzinfo=pytz.utc)
        default_end_datetime = (
                fields.Datetime.to_datetime(self._context.get('default_end_datetime')) or datetime.max).replace(
            tzinfo=pytz.utc)

        if self.env.context.get('current_scale') not in ['week', 'month']:
            start_datetime = max(default_start_datetime, start_datetime.replace(tzinfo=pytz.utc))
            end_datetime = min(default_end_datetime, end_datetime.replace(tzinfo=pytz.utc))
        else:
            start_datetime = default_start_datetime
            end_datetime = default_end_datetime

        # Get slots' resources and current company work intervals.
        work_intervals_per_resource, dummy = resources._get_valid_work_intervals(start_datetime, end_datetime)
        company_calendar = self.env.company.resource_calendar_id
        company_calendar_work_intervals = company_calendar._work_intervals_batch(start_datetime, end_datetime)

        # Export work intervals in UTC
        work_intervals_per_resource[False] = company_calendar_work_intervals[False]
        work_interval_per_resource = defaultdict(list)
        for resource_id, resource_work_intervals in work_intervals_per_resource.items():
            for resource_work_interval in resource_work_intervals:
                work_interval_per_resource[resource_id].append(
                    (resource_work_interval[0].astimezone(pytz.UTC), resource_work_interval[1].astimezone(pytz.UTC))
                )
        # Add the flexible status per resource and the average daily work hours per resource calendar to the output
        flexible_per_resource = {False: False}
        avg_hours_per_resource = {False: 0}
        for resource in set(resources):
            flexible_per_resource[resource.id] = resource._is_flexible()
            if resource._is_fully_flexible():
                avg_hours_per_resource[resource.id] = 24  # set to 24 hours if the resource is fully flexible
            else:
                avg_hours_per_resource[resource.id] = (resource.calendar_id or company_calendar).hours_per_day

        return [work_interval_per_resource, flexible_per_resource, avg_hours_per_resource]