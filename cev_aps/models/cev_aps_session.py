from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from typing import Dict, List, Tuple, Callable, Optional, Literal
from datetime import timedelta
import json
from .cev_aps_scheduler import CevApsScheduler
from pydantic import BaseModel

class Calendar(BaseModel):
    start_time: int
    end_time: int

class Resource(BaseModel):
    id: str
    resource_type: str
    resource_group: str
    type: str
    calendar: List[Calendar]
    cost: float
    capacity: float
    setup_time: float
    processing_speed: float

class Task(BaseModel):
    code: str
    name: str
    resource_type: str
    duration: int
    setup_time: int

class Job(BaseModel):
    id: int
    name: str
    item_code: str
    quantity: int
    tasks: List[Task]
    due_date: int
    priority: int

class Item_Capacity(BaseModel):
    item_code: str
    resource_code: str
    capacity: float
    duration: float
    setup_time: int
    lag_time: int

class ApplyTo(BaseModel):
    resources: List[str]
    task: List[str]

class Rule(BaseModel):
    type: str
    applyTo: ApplyTo
    constraints: str
    value: Optional[str] = None
    unit: Optional[str] = ""

class InputData(BaseModel):
    resources: List[Resource]
    jobs: List[Job]
    item_capacities: List[Item_Capacity]
    horizon: int
    rules: List[Rule]
    central_resource_type: str

class CevApsSchedulingSession(models.Model):
    _name = 'cev.aps.scheduling.session'
    _description = 'Computing Session'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc'

    name = fields.Char(string='Tên', required=True, tracking=True)
    # template_id = fields.Many2one('cev.aps.data.template', string='Template', required=True)
    # algorithm_id = fields.Many2one('cev.aps.algorithm', string='Thuật toán', required=True)
    
    input_data = fields.Text('Input Data (JSON)', help='Dữ liệu đầu vào cho phiên lập lịch, dạng JSON')
    input_file = fields.Binary('Input File', help='File dữ liệu đầu vào (Excel/CSV)')
    input_file_name = fields.Char('Input File Name')
    
    result_data = fields.Text(string='Kết quả (JSON)')
    
    state = fields.Selection([
        ('draft', 'Draft'),
        ('validated', 'Validated'),
        ('calculated', 'calculated'),
        ('saved', 'Saved'),
        ('error', 'Error')
    ], string='Status', default='draft', tracking=True)
    
    is_persistent = fields.Boolean(string='Persistent', default=True)
    error_log = fields.Text(string='Error Log')
    
    schedule_ids = fields.One2many('cev.aps.schedule', 'session_id', string='Production Schedule')
    # resource_ids = fields.One2many('cev.aps.resource', 'session_id', string='Resources')
    # skill_ids = fields.Many2many('cev.aps.skill', string='Task Types')
    start_date = fields.Date(string='Start Date')
    end_date = fields.Date(string='End Date')
    central_resource_type = fields.Selection([
        ('machine', 'Machine'),
        ('tool', 'Tool'),
        ('labor', 'Labor')
    ], string='Central Resource Type', default='machine')
    processing_time = fields.Float(string='Processing Time (minutes)', readonly=True)
    create_date = fields.Datetime(string='Create Date', readonly=True)
    
    rule_ids = fields.One2many('cev.aps.rule', 'session_id', string='Rules')
    
    # task_ids = fields.One2many('cev.aps.task', 'session_id', string='Tasks')
    item_capacity_ids = fields.One2many('cev.aps.item.capacity', 'session_id', string='Item Capacities')

    # json_input_data = fields.Json(string='Input Data (JSON)')
    
    time_unit = fields.Selection([
        ('hours', 'Hours'),
        ('minutes', 'Minutes'),
        ('seconds', 'Seconds')
    ], string='Time unit', default='minutes', required=True, tracking=True)
    
    @api.constrains('input_data')
    def _check_json_format(self):
        for record in self:
            try:
                json.loads(record.input_data)
            except ValueError:
                raise ValidationError(_('Please set valid json for Input Data!'))

    def action_validate(self):
        self.ensure_one()
        # TODO: Implement validation logic
        self.write({'state': 'validated'})

    def action_calculate(self):
        self.ensure_one()
        scheduler = CevApsScheduler(self.input_data)
        result = scheduler.schedule()
    
        if result:
            self.result_data = json.dumps(result)
            # self.write({'state': 'calculated'})
        else:
            self.result_data = _('No feasible solution found.')
        

    def action_save(self):
        self.ensure_one()
        if not self.is_persistent:
            return
        # TODO: Implement save logic
        self.write({'state': 'saved'})

    def action_reset(self):
        self.ensure_one()
        self.write({
            'state': 'draft',
            'result_data': False,
            'error_log': False,
            'processing_time': 0,
            'schedule_ids': [(5, 0, 0)]
        }) 

    def action_open_create_rule_wizard(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Create Rule'),
            'res_model': 'cev.aps.create.rule.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_session_id': self.id},
        }
    
    def action_schedule(self, input_data):
        self.ensure_one()
        # TODO: Implement schedule logic
        self.write({'state': 'scheduled'})

    def convert_to_input_data(self):
        self.ensure_one()
        start_date = fields.Datetime.context_timestamp(self, fields.Datetime.to_datetime(self.start_date))
        end_date = fields.Datetime.context_timestamp(self, fields.Datetime.to_datetime(self.end_date))

        origin_resources = self.env['resource.resource'].search([('resource_type', '=', 'material')])
        origin_planing_order = self.env['mrp.planned.order'].search([])
        #TODO lấy trực tiếp resource và palnning order trên scenario

        resources = [
            Resource(
                id=res.id,
                resource_type=res.skill_id.id,
                resource_group='default',
                type=res.resource_type,
                calendar=[{
                    'start_time': (interval_start - start_date).total_seconds() / 60,
                    'end_time': (interval_stop - start_date).total_seconds() / 60
                } for interval_start, interval_stop, record in res.calendar_id._work_intervals_batch(start_date, end_date)[False]],
                cost=res.cost_per_hour,
                capacity=res.capacity,
                setup_time=res.setup_time,
                processing_speed=res.processing_speed
            ) for res in self.origin_resources
        ]
        jobs = [
            Job(
                id=job.id,
                name=job.name,
                item_code=job.product_id.name,#TODO ngoài item code có thể dùng category
                quantity=job.quantity,
                # tasks=[Task(code=task.code, name=task.name, resource_type=task.skill_id.code, duration=60, setup_time=10) for task in job.task_ids],
                tasks=[Task(code=job.id, name=job.name, resource_type="default", duration=60, setup_time=10) for task in job.task_ids], #Todo: đang fix 1-1 job-task, ần làm thêm
                due_date=job.due_date,
                priority=job.priority
            ) for job in origin_planing_order
        ]
        item_capacities = [
            Item_Capacity(
                item_code=rel.item_code, #TODO có thể thêm trường field - xác định field mapping (name, id, category, ....)
                resource_code=rel.resource_id.id,
                capacity=rel.capacity,
                duration=rel.duration,
                setup_time=rel.setup_time,
                lag_time=rel.lag_time
                ) for rel in self.item_capacity_ids] 
        rules = [
            json.loads(rule.rule_json) for rule in self.rule_ids
        ]
        input_data = InputData(
            resources=resources, 
            jobs=jobs, 
            item_capacities=item_capacities,
            horizon=(end_date - start_date).total_seconds() / 60, 
            rules=rules,
            central_resource_type=self.central_resource_type
        )
        self.input_data = input_data.json()

    def action_save_schedule(self):
        self.ensure_one()
        if not self.result_data:
            return

        result = json.loads(self.result_data)
        schedule_data = result.get('schedule', {}).get('tasks', [])

        # Xóa dữ liệu cũ
        self.env['cev.aps.schedule'].search([('session_id', '=', self.id)]).unlink()
        
        # Tạo dữ liệu mới
        for task_data in schedule_data:
            self.env['cev.aps.schedule'].create({
                'name': task_data['name'],
                'task_id': self.env['cev.aps.task'].search([('code', '=', task_data['task_id'])], limit=1).id,
                'resource_id': self.env['cev.aps.resource'].search([('code', '=', task_data['resource'])], limit=1).id,
                'start_datetime': fields.Datetime.to_datetime(self.start_date) + timedelta(minutes=task_data['start']),
                'end_datetime': fields.Datetime.to_datetime(self.start_date) + timedelta(minutes=task_data['end']),
                'session_id': self.id,
                'state': 'scheduled'
            })

        # self.write({'state': 'saved'})
