from odoo import models, fields, api, _

class CevApsTag(models.Model):
    _name = 'cev.aps.tag'
    _description = 'Tag'

    name = fields.Char(string='Tên', required=True)
    color = fields.Integer(string='Màu sắc')
    resource_ids = fields.Many2many('cev.aps.resource', string='Resource')

    _sql_constraints = [
        ('name_uniq', 'unique(name)', 'Tag name must be unique!')
    ]

class CevApsSkill(models.Model):
    _name = 'cev.aps.skill'
    _description = 'APS Skill'

    name = fields.Char(string='Tên', required=True)
    code = fields.Char(string='Mã', required=True)
    description = fields.Text(string='Mô tả')
    default_duration = fields.Float(string='Thời gian mặc định (giờ)')
    color = fields.Integer(string='Color')
    template_ids = fields.Many2many('cev.aps.data.template', string='Templates')
    
    _sql_constraints = [
        ('code_uniq', 'unique(code)', 'Skill code must be unique!')
    ]

class CevApsJob(models.Model):
    _name = 'cev.aps.job'
    _description = 'Job (Work Order)'

    name = fields.Char('Tên Job', required=True)
    code = fields.Char(string='Code', required=True)
    item_code = fields.Char(string='Item Code', required=True)
    session_id = fields.Many2one('cev.aps.scheduling.session', string='Session')
    task_ids = fields.One2many('cev.aps.task', 'job_id', string='Tasks')
    quantity = fields.Integer(string='Quantity', default=1)
    due_date = fields.Date(string='Due Date')
    priority = fields.Integer(string='Priority', default=0)

class CevApsTask(models.Model):
    _name = 'cev.aps.task'
    _description = 'Công việc'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'job_id, job_sequence, id'

    name = fields.Char(string='Name', required=True, tracking=True)
    code = fields.Char(string='Code', required=True, tracking=True)
    skill_id = fields.Many2one('cev.aps.skill', string='Task Type', required=True)
    description = fields.Html(string='Description')
    session_id = fields.Many2one('cev.aps.scheduling.session', string='Session')

    planned_duration = fields.Float(string='Thời gian dự kiến (giờ)', tracking=True)
    actual_duration = fields.Float(string='Thời gian thực tế (giờ)', tracking=True)
    
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('confirmed', 'Xác nhận'),
        ('in_progress', 'Đang thực hiện'),
        ('done', 'Hoàn thành'),
        ('cancelled', 'Hủy')
    ], string='Trạng thái', default='draft', tracking=True)
    
    tag_ids = fields.Many2many('cev.aps.tag', string='Tags')
    
    job_id = fields.Many2one('cev.aps.job', string='Job')
    item_code = fields.Char(string='Item Code', related='job_id.item_code')
    job_sequence = fields.Integer('Sequence in Job', default=1)
    
    _sql_constraints = [
        ('code_session_uniq', 'unique(code, session_id)', 'Task code must be unique within the same session!')
    ]

    @api.model
    def _search_display_name(self, operator, value):
        """Search by display name"""
        return ['|', ('name', operator, value), ('code', operator, value)]

    @api.onchange('skill_id')
    def _onchange_skill_id(self):
        if self.skill_id and self.skill_id.default_duration:
            self.planned_duration = self.skill_id.default_duration