# -*- coding: utf-8 -*-

from odoo import models, fields, api
import json


class CumulativeChartDemo(models.Model):
    """
    Demo model to demonstrate how to use cumulative_line_chart widget
    """
    _name = 'cumulative.chart.demo'
    _description = 'Demo Model for Cumulative Line Chart Widget'

    name = fields.Char(string='Name', required=True)
    
    # JSON field containing chart data
    chart_data_json = fields.Text(
        string='Chart Data (JSON)',
        help='JSON data format: [{"date": "2024-01-01", "order_qty": 100, "scheduled_qty": 80}, ...]'
    )
    
    # One2many field to store detailed data
    chart_data_lines = fields.One2many(
        'cumulative.chart.demo.line',
        'demo_id',
        string='Detailed Data'
    )

    @api.model
    def get_default_chart_data(self):
        """
        Return sample data to test widget
        """
        return json.dumps([
            {"date": "2024-01-01", "order_qty": 100, "scheduled_qty": 80},
            {"date": "2024-01-02", "order_qty": 150, "scheduled_qty": 120},
            {"date": "2024-01-03", "order_qty": 200, "scheduled_qty": 180},
            {"date": "2024-01-04", "order_qty": 120, "scheduled_qty": 100},
            {"date": "2024-01-05", "order_qty": 180, "scheduled_qty": 160},
        ], ensure_ascii=False, indent=2)


class CumulativeChartDemoLine(models.Model):
    """
    Line model to store detailed data by date
    """
    _name = 'cumulative.chart.demo.line'
    _description = 'Cumulative Chart Data Line'

    demo_id = fields.Many2one(
        'cumulative.chart.demo',
        string='Demo',
        required=True,
        ondelete='cascade'
    )
    
    date = fields.Date(string='Date', required=True)
    order_qty = fields.Float(string='Order Quantity', default=0.0)
    scheduled_qty = fields.Float(string='Scheduled Quantity', default=0.0)
    
    product_id = fields.Many2one(
        'product.product',
        string='Product',
        help='All products will be aggregated together in the chart'
    )

