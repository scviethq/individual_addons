from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import json

class CevApsRule(models.Model):
    _name = 'cev.aps.rule'
    _description = 'Quy tắc sản xuất'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Tên', required=True, tracking=True)
    rule_type = fields.Selection([
        ('resource', 'Resource'),
        ('task', 'Task'),
        ('schedule', 'Schedule')
    ], string='Rule Type')
    session_id = fields.Many2one('cev.aps.scheduling.session', string='Scheduling Session')
    
    rule_json = fields.Text(string='Formula(JSON)', required=True)
    template_ids = fields.Many2many('cev.aps.data.template', string='Templates')
    active = fields.Boolean(default=True, tracking=True)
    description = fields.Html(string='Mô tả')
    

    @api.constrains('rule_json')
    def _check_json_format(self):
        for record in self:
            try:
                json.loads(record.rule_json)
            except ValueError:
                raise ValidationError(_('Quy tắc phải là định dạng JSON hợp lệ!'))

    @api.model
    def _search_display_name(self, operator, value):
        """Tìm kiếm theo tên hiển thị"""
        return ['|', ('name', operator, value), ('code', operator, value)] 

class CevApsCreateRuleWizard(models.TransientModel):
    _name = 'cev.aps.create.rule.wizard'
    _description = 'Create Rule Wizard'

    natural_language_text = fields.Text(string='Natural Language Text', required=True)
    rule_json = fields.Text(string='Generated Rule JSON', readonly=True)
    session_id = fields.Many2one('cev.aps.scheduling.session', string='Session')

    def action_generate_rule(self):
        # Gửi yêu cầu POST đến API
        url = "https://xxx.click"
        headers = {'Content-Type': 'application/json'}
        data = {'text': self.natural_language_text}
        response = requests.post(url, json=data, headers=headers)

        if response.status_code == 200:
            self.rule_json = response.json().get('rule_json', '')
        else:
            raise UserError(_('Failed to generate rule. Please try again.'))

    def action_add_rule(self):
        # Thêm rule vào session
        if self.rule_json:
            self.session_id.rule_ids.create({
                'session_id': self.session_id.id,
                'rule_json': self.rule_json,
                'description': self.natural_language_text
            }) 