from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import timedelta

class CevApsSchedule(models.Model):
    _name = 'cev.aps.schedule'
    _description = 'Schedule'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'start_datetime, id'

    name = fields.Char(string='Tên', required=True, tracking=True)
    task_id = fields.Many2one('cev.aps.task', string='Công việc', required=True)
    # resource_ids = fields.Many2many('cev.aps.resource', string='Tài nguyên')
    resource_id = fields.Many2one('cev.aps.resource', string='Resource')
    
    start_datetime = fields.Datetime(string='Thời gian bắt đầu', required=True, tracking=True)
    end_datetime = fields.Datetime(string='Thời gian kết thúc', required=True, tracking=True)
    duration = fields.Float(string='Thời lượng (giờ)', compute='_compute_duration', store=True)
    
    actual_start = fields.Datetime(string='Thời gian bắt đầu thực tế', tracking=True)
    actual_end = fields.Datetime(string='Thời gian kết thúc thực tế', tracking=True)
    actual_duration = fields.Float(string='Thời lượng thực tế (giờ)', compute='_compute_actual_duration', store=True)
    
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('scheduled', 'Đã lên lịch'),
        ('in_progress', 'Đang thực hiện'),
        ('done', 'Hoàn thành'),
        ('cancelled', 'Hủy')
    ], string='Trạng thái', default='draft', tracking=True)
    
    session_id = fields.Many2one('cev.aps.scheduling.session', string='Phiên tính toán')
    note = fields.Text(string='Ghi chú')
    
    @api.depends('start_datetime', 'end_datetime')
    def _compute_duration(self):
        for record in self:
            if record.start_datetime and record.end_datetime:
                duration = (record.end_datetime - record.start_datetime).total_seconds() / 3600
                record.duration = round(duration, 2)
            else:
                record.duration = 0.0

    @api.depends('actual_start', 'actual_end')
    def _compute_actual_duration(self):
        for record in self:
            if record.actual_start and record.actual_end:
                duration = (record.actual_end - record.actual_start).total_seconds() / 3600
                record.actual_duration = round(duration, 2)
            else:
                record.actual_duration = 0.0

    @api.constrains('start_datetime', 'end_datetime')
    def _check_dates(self):
        for record in self:
            if record.start_datetime and record.end_datetime:
                if record.start_datetime >= record.end_datetime:
                    raise ValidationError(_('Thời gian kết thúc phải sau thời gian bắt đầu!'))

    @api.constrains('actual_start', 'actual_end')
    def _check_actual_dates(self):
        for record in self:
            if record.actual_start and record.actual_end:
                if record.actual_start >= record.actual_end:
                    raise ValidationError(_('Thời gian kết thúc thực tế phải sau thời gian bắt đầu thực tế!')) 