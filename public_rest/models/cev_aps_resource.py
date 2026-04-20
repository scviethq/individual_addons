from odoo import models, fields, api, _

class CevApsResource(models.Model):
    _name = 'cev.aps.resource'
    _description = 'Resource'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name', required=True, tracking=True)
    code = fields.Char(string='Code', required=True, tracking=True)
    type = fields.Selection([
        ('machine', 'Machine'),
        ('tool', 'Tool'),
        ('labor', 'Labor')
    ], string='Resource type', required=True, tracking=True)
    group_id = fields.Many2one('cev.aps.resource.group', string='Resource Group')
    group_code = fields.Char(string='Group Code')
    resource_type = fields.Char(string='Resource type', required=True, tracking=True)
    session_id = fields.Many2one('cev.aps.scheduling.session', string='Scheduling session')
    
    capacity = fields.Float(string='Capacity', tracking=True)
    production_time = fields.Float(
        string='Production time', 
        help='Time to produce one product or one unit of work',
        tracking=True
    )
    efficiency = fields.Float(string='Efficiency', default=100.0, tracking=True)
    cost_per_hour = fields.Float(string='Cost per hour', tracking=True)
    setup_time = fields.Integer(string='Setup time', tracking=True)
    processing_speed = fields.Float(string='Processing speed', tracking=True)
    
    working_calendar_id = fields.Many2one('resource.calendar', string='Working calendar')
    template_ids = fields.Many2many('cev.aps.data.template', string='Templates')
    skill_id = fields.Many2one('cev.aps.skill', string='Task Type', required=True)
    active = fields.Boolean(default=True, tracking=True)
    note = fields.Text(string='Note')
    
    # item_capacity_ids = fields.One2many('cev.aps.item.capacity', 'resource_id', string='Item Efficiencies')
    
    _sql_constraints = [
        ('code_uniq', 'unique(code)', 'Code must be unique!')
    ]

    @api.model
    def _search_display_name(self, operator, value):
        """Search by display name"""
        return ['|', ('name', operator, value), ('code', operator, value)] 

class CevApsResourceGroup(models.Model):
    _name = 'cev.aps.resource.group'
    _description = 'Resource Group'   

    name = fields.Char(string='Name', required=True, tracking=True)
    code = fields.Char(string='Code', required=True, tracking=True)
    resource_ids = fields.One2many('cev.aps.resource', 'group_id', string='Resources')
    active = fields.Boolean(default=True, tracking=True)
    note = fields.Text(string='Note')

class CevApsItemCapacity(models.Model):
    _name = 'cev.aps.item.capacity'
    _description = 'Item capacity Mapping'

    resource_id = fields.Many2one('resource.resource', string='Resource', required=True)
    type = fields.Selection([
        ('batch', 'Batch'),
        ('unit', 'Unit production'),
        ('service', 'Service Task'),
    ], string='Work type', required=True, tracking=True)
    item_code = fields.Char(string='Item Code', required=True)
    production_time = fields.Float(string='Production Time')
    capacity = fields.Float(string='Capacity', compute='_compute_capacity', store=True, readonly=False)
    duration = fields.Float(string='Duration')
    setup_time = fields.Integer(string='Setup Time')
    lag_time = fields.Integer(string='Lag Time')
    session_id = fields.Many2one('cev.aps.scheduling.session', string='Scheduling session')

    @api.depends('production_time')
    def _compute_capacity(self):
        for item in self:
            item.capacity = item.production_time and 60/item.production_time or 0 # 0.5 phút/1sp <=> 120 sp/giờ
