# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo import tools

class MrpScheduleComparison(models.Model):
    _name = 'mrp.schedule.comparison'
    _description = 'Daily comparison report of quantities between Demanđ and Planned Operations'
    _auto = False
    _order = 'date DESC'

    type = fields.Selection([('order', 'Order'), ('schedule', 'Schedule')], string="Type", required=True)
    planned_order_id = fields.Many2one(comodel_name='mrp.planned.order', string='Planned Order')
    origin = fields.Char(related="planned_order_id.origin", string="Origin")
    date = fields.Date(string='Date')
    mrp_area_id = fields.Many2one(comodel_name='mrp.area', string='MRP Area')
    order_qty = fields.Float(string='Order Quantity')
    scheduled_qty = fields.Float(string="Scheduled Quantity")
    mrp_qty = fields.Float(string='Quantity')
    cumulative_order_qty = fields.Float(string="Cumulative Order Qty")
    cumulative_scheduled_qty = fields.Float(string="Cumulative Scheduled Qty")
    product_id = fields.Many2one(comodel_name='product.product', related="planned_order_id.product_id")

    def _query(self):
        return """
            SELECT 
                g.*,
                SUM(g.order_qty) OVER (PARTITION BY plo.product_id, g.mrp_area_id ORDER BY g.date)/COUNT(*) OVER (PARTITION BY g.mrp_area_id, plo.product_id, date) AS cumulative_order_qty,
                SUM(g.scheduled_qty) OVER (PARTITION BY plo.product_id,g.mrp_area_id ORDER BY g.date)/COUNT(*) OVER (PARTITION BY g.mrp_area_id, plo.product_id, date) AS cumulative_scheduled_qty
            FROM
                (SELECT 
                    concat(1,id)::integer AS id,
                    'order' as type,
                    planned_order_id,
                    DATE(due_date) AS date,
                    mrp_area_id,
                    mrp_qty AS order_qty,
                    0 AS scheduled_qty,
                    mrp_qty as mrp_qty
                FROM mrp_planned_operation
                UNION ALL
                SELECT 
                    concat(2,id)::integer AS id,
                    'schedule' as type,
                    planned_order_id,
                    DATE(date_finished) AS date,
                    mrp_area_id,
                    0 AS order_qty,
                    mrp_qty as scheduled_qty,
                    mrp_qty as mrp_qty
                FROM mrp_planned_operation
                WHERE date_finished IS NOT NULL
            ) g
            LEFT JOIN mrp_planned_order plo on g.planned_order_id = plo.id
        """

    def init(self):
        tools.drop_view_if_exists(self._cr, self._table)
        sql = """CREATE or REPLACE VIEW %s as (%s)""" % (self._table, self._query())
        self._cr.execute(sql)
