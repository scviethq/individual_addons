from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import json

class CevApsDataTemplate(models.Model):
    _name = 'cev.aps.data.template'
    _description = 'Template dữ liệu'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Tên', required=True, tracking=True)
    code = fields.Char(string='Mã', required=True, tracking=True)
    structure_json = fields.Text(string='Cấu trúc dữ liệu (JSON)', required=True)
    validation_rules = fields.Text(string='Quy tắc kiểm tra')
    description = fields.Html(string='Mô tả')
    active = fields.Boolean(default=True, tracking=True)

    resource_ids = fields.Many2many('cev.aps.resource', string='Tài nguyên')
    skill_ids = fields.Many2many('cev.aps.skill', string='Loại công việc')
    rule_ids = fields.Many2many('cev.aps.rule', string='Quy tắc')
    
    _sql_constraints = [
        ('code_uniq', 'unique(code)', 'Mã template phải là duy nhất!')
    ]

    @api.constrains('structure_json')
    def _check_json_format(self):
        for record in self:
            try:
                json.loads(record.structure_json)
            except ValueError:
                raise ValidationError(_('Cấu trúc dữ liệu phải là định dạng JSON hợp lệ!'))

    @api.model
    def _search_display_name(self, operator, value):
        """Tìm kiếm theo tên hiển thị"""
        return ['|', ('name', operator, value), ('code', operator, value)] 