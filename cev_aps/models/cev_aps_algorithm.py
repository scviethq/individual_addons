from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import json

class CevApsAlgorithm(models.Model):
    _name = 'cev.aps.algorithm'
    _description = 'Thuật toán lập lịch'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Tên', required=True, tracking=True)
    code = fields.Char(string='Mã', required=True, tracking=True)
    algorithm_type = fields.Selection([
        ('basic', 'Cơ bản'),
        ('genetic', 'Di truyền'),
        ('constraint', 'Ràng buộc'),
        ('custom', 'Tùy chỉnh')
    ], string='Loại thuật toán', required=True)
    
    parameters_json = fields.Text(string='Tham số (JSON)', required=True)
    python_code = fields.Text(string='Mã Python')
    description = fields.Html(string='Mô tả')
    active = fields.Boolean(default=True, tracking=True)
    
    _sql_constraints = [
        ('code_uniq', 'unique(code)', 'Mã thuật toán phải là duy nhất!')
    ]

    @api.constrains('parameters_json')
    def _check_json_format(self):
        for record in self:
            try:
                json.loads(record.parameters_json)
            except ValueError:
                raise ValidationError(_('Tham số phải là định dạng JSON hợp lệ!'))

    @api.constrains('python_code')
    def _check_python_code(self):
        for record in self:
            if record.algorithm_type == 'custom' and not record.python_code:
                raise ValidationError(_('Thuật toán tùy chỉnh phải có mã Python!'))

    @api.model
    def _search_display_name(self, operator, value):
        """Tìm kiếm theo tên hiển thị"""
        return ['|', ('name', operator, value), ('code', operator, value)] 