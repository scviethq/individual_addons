from odoo import fields, models, _, api
from odoo.exceptions import ValidationError
from ..aps_scheduler import ApsScheduler
from .pydantic_model import InputData, Resource, Job, Item_Capacity, Rule, Task
from datetime import timedelta
import json, math


class MRPArea(models.Model):
    _inherit = "mrp.area"

    input_data = fields.Text('Input Data (JSON)', help='Input data for scheduling (JSON)')
    result_data = fields.Text(string='Schedule Result (JSON)')

    state = fields.Selection([
        ('draft', 'Draft'),
        ('validated', 'Validated'),
        ('calculated', 'calculated'),
        ('saved', 'Saved')
    ], string='Status', default='draft', tracking=True)

    start_date = fields.Date(string='Start Date')
    end_date = fields.Date(string='End Date')
    central_resource_type = fields.Selection([
        ('user', 'Human'),
        ('material', 'Material')], string='Central Resource Type', default='material')

    # rule_ids = fields.One2many('cev.aps.rule', 'session_id', string='Rules')

    time_unit = fields.Selection([
        ('hours', 'Hours'),
        ('minutes', 'Minutes'),
        ('seconds', 'Seconds')
    ], string='Time unit', default='minutes', required=True, tracking=True)

    def action_validate(self):
        self.ensure_one()
        # TODO: Implement validation logic
        self.write({'state': 'validated'})

    def action_schedule(self):
        self.ensure_one()
        scheduler = ApsScheduler(self.input_data)
        result = scheduler.schedule()

        if result:
            self.result_data = json.dumps(result)
            self.write({'state': 'calculated'})
        else:
            self.result_data = _('No feasible solution found.')

    # def action_save(self):
    #     self.ensure_one()
    #     if not self.is_persistent:
    #         return
    #     # TODO: Implement save logic
    #     self.write({'state': 'saved'})

    def action_reset(self):
        self.convert_to_input_data()
        self.ensure_one()
        self.write({
            'state': 'draft',
            'result_data': False
        })

    # def action_open_create_rule_wizard(self):
    #     return {
    #         'type': 'ir.actions.act_window',
    #         'name': _('Create Rule'),
    #         'res_model': 'cev.aps.create.rule.wizard',
    #         'view_mode': 'form',
    #         'target': 'new',
    #         'context': {'default_session_id': self.id},
    #     }
    
    def _get_resources(self):
        return self.env['mrp.workcenter'].search([])
    
    def _get_planing_orders(self):
        return self.planned_order_ids

    def convert_to_input_data(self):
        self.ensure_one()
        if not self.start_date or not self.end_date:
            raise ValidationError(_('Start date and end date are required!'))
        start_date = fields.Datetime.context_timestamp(self, fields.Datetime.to_datetime(self.start_date))
        end_date = fields.Datetime.context_timestamp(self, fields.Datetime.to_datetime(self.end_date))
        jobs= []
        resources = []
        for res in self._get_resources():
            res_data = Resource(
                id=str(res.id),
                # resource_type=res.skill_id.id,
                resource_group='default',
                type=res.resource_id.resource_type,
                calendar=[{
                    'start_time': (interval_start - start_date).total_seconds() / 60,
                    'end_time': (interval_stop - start_date).total_seconds() / 60
                } for interval_start, interval_stop, record in res.resource_calendar_id._work_intervals_batch(start_date, end_date)[False]],
                cost=res.costs_hour,
                capacity=res.default_capacity,
                setup_time=res.time_start,
                cleanup_time=res.time_stop,
                labor=[str(l.id) for l in res.employee_ids],
                items_capacities=[Item_Capacity(
                    item_code=str(rel.product_id.id), #TODO: có thể thay thế bằng nhóm các sp (category) - phát triển thêm
                    capacity=rel.capacity, #TODO: phải chuyển đổi theo UOM của sp
                    # duration=rel.duration,
                    setup_time=math.ceil(rel.time_start),
                    cleanup_time=math.ceil(rel.time_stop)
                ) for rel in res.capacity_ids]
                # processing_speed=res.processing_speed
            )
            resources.append(res_data)
        for job in self._get_planing_orders():
            bom_id = self.env["mrp.bom"]._bom_find(job.product_id).get(job.product_id, None)
            if not bom_id:
                continue #TODO
            operations = bom_id.operation_ids
            job_data = Job(
                id=str(job.id),
                name=job.name,
                item_code=str(job.product_id.id),
                quantity=int(math.ceil(job.mrp_qty)),
                tasks=[
                    Task(
                        code=str(op.id),
                        name=op.name,
                        resource_type="default",
                        avail_resources=[str(rid) for rid in op.workcenter_id.get_all_alternatives()],
                        duration=op.time_cycle)
                    for op in operations],
                due_date=int((
                    fields.Datetime.to_datetime(job.due_date) - fields.Datetime.to_datetime(self.start_date)
                ).total_seconds() / 60),
                priority=1
            )
            jobs.append(job_data)

        rules = [
            # json.loads(rule.rule_json) for rule in self.rule_ids
        ]
        input_data = InputData(
            resources=resources,
            jobs=jobs,
            horizon=(end_date - start_date).total_seconds() / 60,
            rules=rules,
            central_resource_type=self.central_resource_type
        )
        self.input_data = input_data.model_dump_json()

    def action_save_schedule(self):
        self.ensure_one()
        if not self.result_data:
            return

        result = json.loads(self.result_data)
        schedule_data = result.get('schedule', {}).get('tasks', [])

        # Xóa dữ liệu cũ
        # TODO: Xóa dữ liệu cũ ( có thể đã deployed)

        # Tạo dữ liệu mới
        # for task_data in schedule_data:
        #     self.env['cev.aps.schedule'].create({
        #         'name': task_data['name'],
        #         'task_id': self.env['cev.aps.task'].search([('code', '=', task_data['task_id'])], limit=1).id,
        #         'resource_id': self.env['cev.aps.resource'].search([('code', '=', task_data['resource'])], limit=1).id,
        #         'start_datetime': fields.Datetime.to_datetime(self.start_date) + timedelta(minutes=task_data['start']),
        #         'end_datetime': fields.Datetime.to_datetime(self.start_date) + timedelta(minutes=task_data['end']),
        #         'session_id': self.id,
        #         'state': 'scheduled'
        #     })
