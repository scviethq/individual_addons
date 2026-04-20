# -*- coding: utf-8 -*-
from email.policy import default

from odoo import models, fields, api, _
from datetime import timedelta, datetime, time, timezone
from odoo.exceptions import ValidationError, UserError
import pytz
import json
import math
import logging
import requests
from ..aps_scheduler import ApsScheduler
from .pydantic_model import InputData, Resource, Job, Item_Capacity, Task, Labor, Constraints

_logger = logging.getLogger(__name__)


class MrpScenario(models.Model):
    _inherit = "mrp.area"
    _description = "Planned Scenario"

    constraint_ids = fields.Many2many("mrp.planned.constraint", copy=False, string="MRP Constraint")
    planned_operation_ids = fields.One2many(
        "mrp.planned.operation", "mrp_area_id", copy=False, string="Planned Operation", ondelete="cascade")
    planned_operation_count = fields.Integer(compute='_compute_planned_operation_count')
    #Scheduling fields
    input_data = fields.Text('Input Data (JSON)', help='Input data for scheduling (JSON)')
    result_data = fields.Text(string='Schedule Result (JSON)')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('validated', 'Validated'),
        ('calculated', 'calculated'),
        ('saved', 'Saved')
    ], string='Status', default='draft', tracking=True)
    central_resource_type = fields.Selection([
        ('user', 'Human'),
        ('material', 'Material')], string='Central Resource Type', default='material')
    optimization_type = fields.Selection(
        selection=[
            ('makespan', 'Makespan'),
            ('total_cost', 'Total Cost'),
            # ('total_idle_time', 'Total Idle Time'),
            # ('total_overtime', 'Total Overtime'),
        ], default='makespan', required=True, string='Optimization Type'
    )
    max_time_in_seconds = fields.Integer(string="Maximum Scheduled Time(seconds)", default=60)
    actual_runtime = fields.Integer(string="Actual Runtime(seconds)", readonly=True)
    soft_params = fields.Char(string="Soft parameters", readonly=True)
    resource_group_ids = fields.One2many("mrp.planning.resource", "mrp_area_id", copy=False, string="Resources", ondelete="cascade")
    resource_capacity_ids = fields.One2many("mrp.resource.capacity", "mrp_area_id", copy=False, string="Resources capacity", ondelete="cascade")
    makespan = fields.Datetime(string="Result Makespan", readonly=True, copy=False)
    total_cost = fields.Integer(string="Result Total Cost", readonly=True, copy=False)
    total_overtime = fields.Integer(string="Ressult Total Overtime(minutes)", readonly=True, copy=False)

    def _check_onboard_step_state(self):
        res = super(MrpScenario, self)._check_onboard_step_state()
        res.update ({"action_open_step_mrp_resources": len(self.resource_group_ids) and 'done' or 'not_done'})
        return res

    def action_compute(self):
        res = super(MrpScenario, self).action_compute()
        for plo in self.planned_order_ids:
            plo.generate_operation()
        for plo in self.planned_order_ids:
            depends_plo = plo.mrp_move_down_ids.mapped('planned_order_ids')
            plo.operations.write({'blocked_by_ids': [(4, op.id) for op in depends_plo.operations]})
        # self.action_generate_operation()
        return res

    @api.depends('planned_operation_ids')
    def _compute_planned_operation_count(self):
        for rec in self:
            rec.planned_operation_count = len(self.planned_operation_ids)

    def action_open_planned_operation(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('cev_aps2.action_mrp_planned_operation')
        action['domain'] = [('mrp_area_id', '=', self.id)]
        if self.start_date:
            if isinstance(action["context"], str): action["context"] = json.loads(action["context"])
            action["context"].update({
                "initialDate": self.start_date
            })
        return action

    # def action_generate_operation(self):
    #     self.ensure_one()
    #     if not self.start_date or not self.end_date:
    #         raise ValidationError(_('Start date and end date are required!'))
    #     for plo in self.planned_order_ids.filtered(lambda plo: plo.due_date <= self.end_date):
    #         bom_id = plo.product_mrp_area_id.supply_bom_id
    #         if not bom_id:
    #             continue
    #         if not bom_id.operation_ids:
    #             raise UserError(_("Please set operations for BOM %s" % bom_id.name))
    #         for operation in bom_id.operation_ids:
    #             self.env['mrp.planned.operation'].create({
    #             'name': f"{plo.code}_{operation.name}",
    #             'mrp_area_id': self.id,
    #             'planned_order_id': plo.id,
    #             'operation_id': operation.id,
    #             # 'sequence': operation.sequence,
    #         })
    #     for plo in self.planned_order_ids.filtered(lambda plo: plo.due_date <= self.end_date):
    #         if plo.mrp_move_down_ids:
    #             depends_plo = plo.mrp_move_down_ids.mapped('planned_order_ids')
    #             plo.operations.write({'blocked_by_ids': [(4, op.id) for op in depends_plo.operations]})

    def action_init_resources(self):
        self.ensure_one()
        self.resource_group_ids.unlink()
        vals = []
        multi_level_boms = self._get_child_boms(max_level=10)
        operations = multi_level_boms.operation_ids
        resource_groups = {}
        for op in operations:
            avail_groups = op.workcenter_id.mapped('resource_id.group_ids')
            if not avail_groups:
                raise UserError(_(f"Please enter Resorce group for resource {op.workcenter_id.name}"))
            for gr in avail_groups:
                if gr not in resource_groups:
                    resource_groups[gr] = []
                resource_groups[gr].append(op.id)
        for gr in resource_groups:
            vals.append({
                'mrp_area_id': self.id,
                'resource_group_id': gr.id,
                'operation_ids': resource_groups.get(gr, [])
            })
        self.env['mrp.planning.resource'].create(vals)
        for pr in self.resource_group_ids:
            pr._gen_detail_capacities()
    
    def _get_child_boms(self, max_level=10):
        """
        Tính đệ quy tìm tất cả BOM con (child_bom_id) trong vòng n cấp.
        :param max_level: số cấp tối đa đệ quy (mặc định 10)
        :return: recordset các bom con (mrp.bom)
        """
        self.ensure_one()
        result_boms = self.env['mrp.bom']
        boms_to_check = self.bom_ids
        seen_bom_ids = set()
        level = 0
        while boms_to_check and level < max_level:
            next_boms = self.env['mrp.bom']
            for bom in boms_to_check:
                if bom.id not in seen_bom_ids:
                    seen_bom_ids.add(bom.id)
                    result_boms += bom
                    child_boms = bom.bom_line_ids.mapped('child_bom_id').filtered(lambda x: x)
                    next_boms += child_boms
            boms_to_check = next_boms
            level += 1
        return result_boms

    def action_gennerate_capacity(self):
        self.ensure_one()
        for res_group in self.resource_group_ids:
            res_group._gen_detail_capacities()

    def action_open_comparision(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('cev_aps2.action_mrp_schedule_comparison')
        action['domain'] = [('mrp_area_id', '=', self.id)]
        return action

    def action_open_resources(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('cev_aps2.cev_mrp_resource_capacity_action') #cev_mrp_planning_resource_action
        action['domain'] = [('mrp_area_id', '=', self.id)]
        return action

    def action_schedule(self, recompute_percent=100):
        self.ensure_one()
        planned_operations = self.env['mrp.planned.operation'].search([
            ('mrp_area_id', '=', self.id),
            ('state', '=', 'planned')
        ])
        planned_operations.write({'state': 'draft'})
        input_data = self.convert_to_input_data()
        self.input_data = input_data.model_dump_json()
        scheduler = ApsScheduler(input_data)
        result = scheduler.schedule(percent=recompute_percent)

        if result and result.get('status', '') == "success":
            self.result_data = json.dumps(result)
            self._action_save_schedule(result)
            # self.write({'state': 'calculated'})
        
            action = self.env['ir.actions.act_window']._for_xml_id('cev_aps2.action_mrp_planned_operation')
            action['domain'] = [('mrp_area_id', '=', self.id)]
            action['views'] = [(False, 'gantt'), (False, 'list'), (False, 'graph'), (False, 'pivot')]
            if self.start_date:
                if isinstance(action["context"], str): action["context"] = json.loads(action["context"])
                action["context"].update({
                    "initialDate": self.start_date,
                })
            return action
        else:
            self.result_data = _('No feasible solution found.')
            # Thông báo không tìm thấy phương án sắp xếp
            view = self.env.ref('cev_aps2.view_no_solution_wizard_form')
            context = self.env.context.copy()
            context.update({
                'default_mrp_area_id': self.id,
            })
            return {
                'name': _('No feasible solution found'),
                'type': 'ir.actions.act_window',
                'res_model': 'no.solution.wizard',
                'view_mode': 'form',
                'view_id': view.id,
                'target': 'new',
                'context': context,
            }
            self.result_data = _('No feasible solution found.')

    def action_reset(self):
        self.convert_to_input_data()
        self.ensure_one()
        self.write({
            'state': 'draft',
            'result_data': False
        })

    def _get_resources(self):
        # return self.env['mrp.workcenter'].search([])
        #Gom capacity theo resource_code
        resource_summary = {}
        op_avail_resources = {}
        for cap in self.resource_capacity_ids.filtered(lambda c: not c.exclude):
            if cap.resource_variant_code not in resource_summary:
                resource_summary[cap.resource_variant_code] = []
            resource_summary[cap.resource_variant_code].append(cap)
            if not cap.operation_tmpl_id:
                continue
            if cap.operation_tmpl_id not in op_avail_resources:
                op_avail_resources[cap.operation_tmpl_id] = []
            op_avail_resources[cap.operation_tmpl_id].append(cap.resource_variant_code)
        return resource_summary, op_avail_resources

    def _get_planing_orders(self):
        return self.planned_order_ids

    def convert_to_input_data(self):
        self.ensure_one()
        # start_date = pytz.utc.localize(min(self.planned_operation_ids.mapped('release_date')))
        # end_date = pytz.utc.localize(max(self.planned_operation_ids.mapped('due_date')) + timedelta(days=30))
        start_date = pytz.timezone(self.env.user.tz).localize(fields.Datetime.to_datetime(self.start_date))
        end_date = pytz.timezone(self.env.user.tz).localize(fields.Datetime.to_datetime(self.start_date) + timedelta(days=30))

        jobs = []
        resources = []
        labors = []

        resource_list, op_avail_resources = self._get_resources()
        for res_code in resource_list:
            res = resource_list[res_code][0].resource_id
            entity_infor = res._get_entity_infor()
            res_data = Resource(
                id=res_code,
                resource_group=str(res.group_ids),
                type=res.resource_type,
                calendar=[{
                    'start_time': (interval_start - start_date).total_seconds() / 60,
                    'end_time': (interval_stop - start_date).total_seconds() / 60
                } for interval_start, interval_stop, record in
                    res.calendar_id._work_intervals_batch(start_date, end_date, resources=res)[res.id]],
                cost=entity_infor.get('costs_hour', 1),
                capacity=1, #res.default_capacity,
                setup_time=15, #res.time_start,
                cleanup_time=15, #res.time_stop,
                labors=[], #[str(l.id) for l in res.employee_ids],
                items_capacities=[Item_Capacity(
                    item_code=str(rel.bom_id.id),
                    # TODO: có thể thay thế bằng nhóm các sp (category) - phát triển thêm
                    capacity=rel.capacity,  # TODO: phải chuyển đổi theo UOM của sp
                    # duration=rel.duration,
                    setup_time=math.ceil(rel.time_start),
                    cleanup_time=math.ceil(rel.time_stop)
                ) for rel in resource_list[res_code]]
            )
            resources.append(res_data)

        # for labor in resource_list.mapped('workcenter_id.employee_ids'):
        #     labor_data = Labor(
        #         id=str(labor.id),
        #         name=labor.name,
        #         calendar=[{
        #             'start_time': (interval_start - start_date).total_seconds() / 60,
        #             'end_time': (interval_stop - start_date).total_seconds() / 60
        #         } for interval_start, interval_stop, record in
        #             labor.resource_calendar_id._work_intervals_batch(start_date, end_date)[False]]
        #     )
        #     labors.append(labor_data)
        #TODO

        for job in self.planned_order_ids.filtered( lambda plo: plo.mrp_action == 'manufacture' and plo.due_date <= self.end_date): # Chỉ lấy các PLO sản xuất
            operations = self.env['mrp.planned.operation'].search([('planned_order_id', '=', job.id)])
            job_bom = self.env['mrp.bom']._bom_find(job.product_id)
            job_data = Job(
                id=str(job.id),
                name=job.name,
                item_code=str(job_bom[job.product_id].id), #TODO mapp fit bom
                quantity=int(math.ceil(job.mrp_qty)),
                tasks=[
                    Task(
                        code=str(op.id),
                        name=op.name,
                        locked_keys=op.locked_keys or '',
                        release_time=op.release_date and int((pytz.utc.localize(op.release_date) - start_date).total_seconds() / 60) or 0,
                        start_time=op.date_start and int((pytz.utc.localize(op.date_start) - start_date).total_seconds() / 60) or 0,
                        end_time=op.date_finished and int((pytz.utc.localize(op.date_finished) - start_date).total_seconds() / 60) or 0,
                        resource_type="default",
                        avail_resources= op_avail_resources[op.operation_id],
                        depend_on_ids=[str(dep.id) for dep in op.blocked_by_ids],
                        duration=op.operation_id.time_cycle)
                    for op in operations],
                due_date=int((pytz.utc.localize(fields.Datetime.to_datetime(job.due_date)) - start_date).total_seconds() / 60),
                priority=1
            )
            jobs.append(job_data)

        constraints = Constraints(
            start_soon=any(c for c in self.constraint_ids if c.formula == "start_soon"),
            minimize_idle_time=any(c for c in self.constraint_ids if c.formula == "minimize_idle_time"),
            after_release_date=any(c for c in self.constraint_ids if c.formula == "after_release_date"),
        )
        input_data = InputData(
            resources=resources,
            jobs=jobs,
            horizon=(end_date - start_date).total_seconds() / 60,
            max_time_in_seconds=self.max_time_in_seconds,
            constraints=constraints,
            central_resource_type=self.central_resource_type,
            optimize=self.optimization_type,
            labors=labors
        )
        return input_data
        # self.input_data = input_data.json()
    
    def _action_save_schedule(self, resultObj):
        self.ensure_one()
        # if not result and not self.result_data:
        #     return
        user_tz = pytz.timezone(self.env.user.tz or 'UTC')
        # start_date = min(self.planned_operation_ids.mapped('release_date'))
        # start_date = user_tz.localize(datetime.combine(start_date, time(0, 0))).astimezone(pytz.UTC).replace(tzinfo=None) # Đổi về 00 giờ timezone trong trường hợp đang không có ca
        start_date = pytz.timezone(user_tz).localize(fields.Datetime.to_datetime(self.start_date))

        #Đổi lại về UTC để tính toán kết quả lưu lại
        start_date = start_date.astimezone(pytz.UTC).replace(tzinfo=None)
        result = resultObj or json.loads(self.result_data)
        schedule_data = result.get('schedule', {}).get('tasks', [])
        self.soft_params = result.get('schedule', {}).get("soft_params")
        resource_list, _ = self._get_resources()
        self.makespan = start_date + timedelta(
            minutes=result.get('schedule', {}).get('makespan', None)
        )
        self.total_cost = result.get('schedule', {}).get('total_cost', None)
        self.total_overtime = result.get('schedule', {}).get('total_overtime', None)
        self.actual_runtime = result.get('schedule', {}).get('actual_runtime', None)
        # update dữ liệu
        for task_data in schedule_data:
            origin_operation = self.env['mrp.planned.operation'].search([('id', '=', task_data['task_id'])], limit=1)
            if task_data['index'] == '0':
                operation = origin_operation
            else:
                operation = origin_operation.copy()
            operation.write({
                'date_start': start_date + timedelta(minutes=task_data['start']),
                'date_finished': start_date + timedelta(minutes=task_data['end']),
                'duration': task_data['end'] - task_data['start'],
                # 'resource_code': int(task_data['resource']),
                'resource_code': task_data['resource'],
                'resource_id': int(task_data['resource']),
                'mrp_qty': int(task_data['quantity_on_res']),
                'resource_name': resource_list[task_data['resource']] and resource_list[task_data['resource']][0].resource_variant_name or '',
                # 'workcenter_id': int(task_data['resource_group']),
                'state': 'planned'
            })

class MultiLevelMrp(models.TransientModel):
    _inherit = "mrp.multi.level"

    @api.model
    def _init_mrp_move_from_stock_move(self, product_mrp_area):
        external_url = self.env["ir.config_parameter"].sudo().get_param("cev_aps2.mrp_external_inventory")
        if not external_url:
            return super(MultiLevelMrp, self)._init_mrp_move_from_stock_move(product_mrp_area)

        action = self.env.ref('cev_aps2.action_server_init_mrp_from_external_stock_move').with_context(
            active_model=product_mrp_area._name,
            active_ids=product_mrp_area.ids,
            active_id=product_mrp_area.id,
        )
        try:
            action.run()
            return True
        except Exception as e:
            _logger.warning(
                'MRP init from external stock move: scenario <%s> encountered server action issue %s',
                product_mrp_area.id, str(e),
                exc_info=True)
            return True

    @api.model
    def _get_external_inventory(self, product_id, location_id):
        external_url = self.env["ir.config_parameter"].sudo().get_param("cev_aps2.mrp_external_inventory")
        response = requests.post(external_url, json={
            'product_id': product_id,
            'location_id': location_id
        })
        if response.status_code != 200:
            _logger.error("Request failed (%s): %s", response.status_code, response.text)
            return []

        try:
            move_vals = response.json()
        except ValueError:
            _logger.error("Response is not valid JSON: %s", response.text)
            move_vals = []
        return move_vals




class MrpPlannedOrder(models.Model):
    _inherit = 'mrp.planned.order'

    operations = fields.One2many('mrp.planned.operation', 'planned_order_id', string="Operations")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('code', _("New")) == _("New"):
                seq_date = fields.Datetime.context_timestamp(
                    self, fields.Datetime.to_datetime(vals['due_date'])
                ) if 'due_date' in vals else None
                vals['code'] = self.env['ir.sequence'].with_company(vals.get('company_id')).next_by_code(
                    'mrp.planned.order', sequence_date=seq_date) or _("New")

        return super().create(vals_list)

    def generate_operation(self):
        self.ensure_one()
        bom_id = self.product_mrp_area_id.supply_bom_id
        if not bom_id:
            return
        if not bom_id.operation_ids:
            raise ValidationError(_("Please set operations for BOM %s" % bom_id.name))
        for operation in bom_id.operation_ids:
            self.env['mrp.planned.operation'].create({
                'planned_order_id': self.id,
                'name': f"{self.code}_{operation.name}",
                'mrp_area_id': self.mrp_area_id.id,
                'operation_id': operation.id,
            })

class MrpResourceCapacity(models.Model):
    _name = "mrp.resource.capacity"
    _inherit = "mrp.workcenter.capacity"

    mrp_area_id = fields.Many2one(comodel_name="mrp.area", required=True, string="Scenario")
    workcenter_id = fields.Many2one(required=False)
    bom_id = fields.Many2one(comodel_name="mrp.bom", string="Product", readonly=True)
    group_id = fields.Many2one(comodel_name="mrp.planning.resource", string="Product", ondelete="cascade")
    product_id = fields.Many2one(required=False, string="Product Variants", readonly=True)
    operation_tmpl_id = fields.Many2one('mrp.routing.workcenter', 'Operation', readonly=True)
    resource_variant_name = fields.Text(String="Variant")
    resource_variant_code = fields.Text(String="R.Code")
    existed = fields.Boolean(string="Existed", related="resource_id.active")
    resource_id = fields.Many2one(
        'resource.resource', 'Resource',
        auto_join=True, index=True, ondelete='restrict', required=True, readonly=True)
    resource_type = fields.Selection(related="resource_id.resource_type", string="Resource type")
    capacity_type = fields.Selection([('default', 'Default'), ('specific', 'Specific Capacity')], string='Note')
    exclude = fields.Boolean(string="Exclude from schedule")
    capacity = fields.Float(group_operator="avg")

    _sql_constraints = [
        ('positive_capacity', 'CHECK(capacity > 0)', 'Capacity should be a positive number.'),
        ('unique_product_per_area', 'UNIQUE(resource_variant_code, bom_id, product_id, mrp_area_id)',
         'Product capacity should be unique for each workcenter in each scenario.'),
    ]


class MrpPlanningResource(models.Model):
    _name = 'mrp.planning.resource'
    _description = "Resource's snap shot for planning"

    mrp_area_id = fields.Many2one('mrp.area', string='Scenario', required=True)
    resource_group_id = fields.Many2one('mrp.resource.group', string="Resource Group", readonly=True)
    operation_ids = fields.Many2many('mrp.routing.workcenter', 'Operations')
    resource_ids = fields.Many2many(
        'resource.resource',
        compute="_compute_apply_resources", store=True,
        context={'active_test': False},
        string="Resources", readonly=False)
    quantity = fields.Integer(string='Quantity', compute="_compute_quantity", store=True, inverse='_set_avai_resource')
    on_group_qty = fields.Integer(string="Group's Quantity", compute="_compute_group_quantity")
    capacity_ids = fields.One2many('mrp.resource.capacity', 'group_id', string="Details", ondelete="cascade")
    not_sync = fields.Boolean(string='Not Sync', default=False)
    name = fields.Char(related="resource_group_id.name", readonly=True)

    def _gen_detail_capacities(self):
        self.ensure_one()
        self.capacity_ids.unlink()
        # group_id = self.resource_group_id
        capacity_vals = []
        for op in self.operation_ids:
            resources = self.resource_ids
            for resource in resources:
                woc = self.env['mrp.workcenter'].search([('resource_id', '=', resource.id)])
                avai_caps = woc and woc.capacity_ids.filtered(lambda c:
                    c.product_id == op.bom_id.product_id or c.product_id.product_tmpl_id == op.bom_id.product_tmpl_id
                ) or []
                if not avai_caps:
                    capacity_vals+= [(0,0, {
                        "mrp_area_id": self.mrp_area_id.id,
                        "resource_id": resource.id,
                        "operation_tmpl_id": op.id,
                        "bom_id": op.bom_id.id,
                        'resource_variant_name': f"{resource.name}",
                        'resource_variant_code': f"{resource.id}",
                        "capacity": woc and woc.default_capacity or 1,
                        "time_start": woc and woc.time_start and 15,
                        "time_stop": woc and woc.time_stop and 15,
                        "capacity_type": "default"
                    })]
                for cap in avai_caps:
                    capacity_vals+= [(0, 0, {
                        'product_id': cap.product_id.id,
                        'mrp_area_id': self.mrp_area_id.id,
                        'bom_id': op.bom_id.id,
                        "operation_tmpl_id": op.id,
                        'resource_id': resource.id,
                        'resource_variant_name': f"{resource.name}",
                        'resource_variant_code': f"{resource.id}",
                        'capacity': cap.capacity,
                        'time_start': cap.time_start,
                        'time_stop': cap.time_stop,
                    })]
        self.capacity_ids = capacity_vals
        self.not_sync = False

    def _compute_group_quantity(self):
        for rec in self:
            rec.on_group_qty = rec.resource_group_id and len(rec.resource_group_id.resource_ids)

    @api.depends('resource_group_id')
    def _compute_apply_resources(self):
        for rec in self:
            rec.resource_ids = rec.resource_group_id.resource_ids.filtered(lambda r: r.active == True)

    @api.depends('resource_ids')
    def _compute_quantity(self):
        for rec in self:
            rec.quantity = len(rec.resource_ids)

    def _set_avai_resource(self):
        for rec in self:
            group_id = rec.resource_group_id
            if not group_id:
                pass

            create_more = rec.quantity > len(group_id.resource_ids) and rec.quantity - len(group_id.resource_ids) or 0
            for i in range(create_more):
                dumpy_resource = group_id.resource_ids[-1].copy({
                    "active": False,
                })
                dumpy_resource.name = f"Dumpmy {group_id.name}_{dumpy_resource.id}"

            differ = rec.quantity - len(rec.resource_ids)
            if(differ>0):
                rec.resource_ids = rec.resource_ids | (group_id.resource_ids - rec.resource_ids)[:differ]
            if(differ<0):
                rec.resource_ids = rec.resource_ids[:rec.quantity]

    def write(self, vals):
        if 'quantity' in vals and vals['quantity'] != self.quantity:
            vals['not_sync'] = True
        return super(MrpPlanningResource, self).write(vals)


class OnboardingStep(models.Model):
    _inherit = 'onboarding.onboarding.step'

    @api.model
    def action_open_step_mrp_resources(self):
        scenario_id = self._get_context_scenario()
        if not scenario_id.resource_group_ids:
            scenario_id.action_init_resources()
        return scenario_id.action_open_resources()