# -*- coding: utf-8 -*-

from odoo import models, fields, api


class GanttDemo(models.Model):
    _name = 'cev.gantt.demo'
    _description = 'Gantt Demo Model'
    _order = 'name'

    name = fields.Char('Schedule Name', required=True)
    description = fields.Text('Description')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('running', 'Running'),
        ('done', 'Done'),
        ('cancel', 'Cancelled')
    ], string='Status', default='draft', required=True)
    
    # JSON field containing schedule data
    schedule_data = fields.Text('Schedule Data', 
                               help='JSON data containing tasks, resources, and schedule information',
                               default='{"tasks": [], "makespan": 0, "total_cost": 0, "dependencies": []}')
    
    # Computed fields for display
    task_count = fields.Integer('Task Count', compute='_compute_task_count')
    resource_count = fields.Integer('Resource Count', compute='_compute_resource_count')
    makespan_display = fields.Char('Makespan', compute='_compute_makespan_display')
    
    @api.depends('schedule_data')
    def _compute_task_count(self):
        for record in self:
            try:
                import json
                data = json.loads(record.schedule_data or '{}')
                record.task_count = len(data.get('tasks', []))
            except (json.JSONDecodeError, TypeError):
                record.task_count = 0
    
    @api.depends('schedule_data')
    def _compute_resource_count(self):
        for record in self:
            try:
                import json
                data = json.loads(record.schedule_data or '{}')
                tasks = data.get('tasks', [])
                resources = set(task.get('resource', '') for task in tasks)
                record.resource_count = len(resources)
            except (json.JSONDecodeError, TypeError):
                record.resource_count = 0
    
    @api.depends('schedule_data')
    def _compute_makespan_display(self):
        for record in self:
            try:
                import json
                data = json.loads(record.schedule_data or '{}')
                makespan = data.get('makespan', 0)
                hours = makespan // 60
                minutes = makespan % 60
                record.makespan_display = f"{hours}h {minutes}m"
            except (json.JSONDecodeError, TypeError):
                record.makespan_display = "0h 0m"
    
    def action_load_sample_data(self):
        """Load sample schedule data"""
        self.ensure_one()
        sample_data = {
            "tasks": [
                {
                    "job_id": "WO1",
                    "name": "WO1_op1_1",
                    "task_id": "op1_1",
                    "resource": "R-MX02",
                    "start": 360,
                    "end": 420,
                    "quantity_on_res": 100
                },
                {
                    "job_id": "WO1",
                    "name": "WO1_op1_2",
                    "task_id": "op1_2",
                    "resource": "R-PK01",
                    "start": 420,
                    "end": 460,
                    "quantity_on_res": 100
                },
                {
                    "job_id": "WO2",
                    "name": "WO2_op2_1",
                    "task_id": "op2_1",
                    "resource": "R-MX02",
                    "start": 60,
                    "end": 150,
                    "quantity_on_res": 80
                },
                {
                    "job_id": "WO2",
                    "name": "WO2_op2_2",
                    "task_id": "op2_2",
                    "resource": "R-HP01",
                    "start": 150,
                    "end": 208,
                    "quantity_on_res": 80
                },
                {
                    "job_id": "WO3",
                    "name": "WO3_op3_1",
                    "task_id": "op3_1",
                    "resource": "R-MX01",
                    "start": 60,
                    "end": 145,
                    "quantity_on_res": 150
                },
                {
                    "job_id": "WO3",
                    "name": "WO3_op3_2",
                    "task_id": "op3_2",
                    "resource": "R-PK01",
                    "start": 145,
                    "end": 200,
                    "quantity_on_res": 150
                },
                {
                    "job_id": "WO3",
                    "name": "WO3_op3_3",
                    "task_id": "op3_3",
                    "resource": "R-HP01",
                    "start": 208,
                    "end": 308,
                    "quantity_on_res": 150
                },
                {
                    "job_id": "WO4",
                    "name": "WO4_op4_1",
                    "task_id": "op4_1",
                    "resource": "R-MX02",
                    "start": 150,
                    "end": 261,
                    "quantity_on_res": 240
                },
                {
                    "job_id": "WO4",
                    "name": "WO4_op4_2",
                    "task_id": "op4_2",
                    "resource": "R-HP01",
                    "start": 360,
                    "end": 514,
                    "quantity_on_res": 240
                }
            ],
            "makespan": 514,
            "total_cost": 514,
            "dependencies": [
                {
                    "task_id": "op1_2",
                    "depends_on_task_id": "op1_1",
                    "dependency_type": "finish_to_start",
                    "lag_time": 0
                },
                {
                    "task_id": "op2_2",
                    "depends_on_task_id": "op2_1",
                    "dependency_type": "finish_to_start",
                    "lag_time": 0
                },
                {
                    "task_id": "op3_2",
                    "depends_on_task_id": "op3_1",
                    "dependency_type": "finish_to_start",
                    "lag_time": 0
                },
                {
                    "task_id": "op3_3",
                    "depends_on_task_id": "op3_2",
                    "dependency_type": "finish_to_start",
                    "lag_time": 8
                }
            ]
        }
        
        import json
        self.schedule_data = json.dumps(sample_data, indent=2)
        return True
