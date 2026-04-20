# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import UserError
from datetime import datetime, timedelta
from collections import defaultdict
import json
import logging

_logger = logging.getLogger(__name__)


class RccpAnalysis(models.Model):
    _name = 'rccp.analysis'
    _description = 'Rough Cut Capacity Planning Analysis'

    name = fields.Char(string='Name', required=True, default='RCCP Analysis')
    date_from = fields.Date(string='Date From', required=True)
    date_to = fields.Date(string='Date To', required=True)
    time_range = fields.Selection([
        ('current_year', 'Current Year'),
        ('next_year', 'Next Year'),
        ('custom', 'Custom'),
    ], string='Time Range', default='current_year', required=True)
    interval_type = fields.Selection([
        ('week', 'Weekly'),
        ('month', 'Monthly'),
    ], string='Interval Type', default='week', required=True)

    @api.model
    def get_external_demand(self, date_from, date_to):
        """
        Simulate fetching JSON data from an external API.
        Format: [{"date": "YYYY-MM-DD", "product_code": "P01", "qty": 100}]
        """
        _logger.info(f"Fetching external demand from {date_from} to {date_to}")
        
        # Simulate API call - In production, replace with actual API call
        # Example: requests.get('https://api.example.com/demand', params={...})
        
        # Mock data for demonstration
        mock_data = []
        current_date = datetime.strptime(str(date_from), '%Y-%m-%d').date()
        end_date = datetime.strptime(str(date_to), '%Y-%m-%d').date()
        
        # Generate sample data
        product_codes = ['P01', 'P02', 'P03', 'P04', 'P05']
        day_count = 0
        
        while current_date <= end_date:
            for product_code in product_codes:
                if day_count % 3 == 0:  # Simulate some days having demand
                    mock_data.append({
                        "date": current_date.strftime('%Y-%m-%d'),
                        "product_code": product_code,
                        "qty": 100 + (day_count * 10) % 500
                    })
            current_date += timedelta(days=1)
            day_count += 1
        
        return json.dumps(mock_data)

    @api.model
    def calculate_rccp_data(self, time_range, interval_type):
        """
        Calculate RCCP data based on:
        - Work Centers from product BoMs
        - Required Hours: Demand Qty * Workcenter Time Cycle
        - Available Hours: Based on resource.calendar of Workcenter
        - Group by interval_type (Week or Month)
        """
        _logger.info(f"Calculating RCCP data: time_range={time_range}, interval_type={interval_type}")
        
        # Determine date range
        today = fields.Date.today()
        if time_range == 'current_year':
            date_from = today.replace(month=1, day=1)
            date_to = today.replace(month=12, day=31)
        elif time_range == 'next_year':
            date_from = today.replace(year=today.year + 1, month=1, day=1)
            date_to = today.replace(year=today.year + 1, month=12, day=31)
        else:
            # Custom - use current year as default
            date_from = today.replace(month=1, day=1)
            date_to = today.replace(month=12, day=31)
        
        # Get external demand
        demand_json = self.get_external_demand(date_from, date_to)
        demand_data = json.loads(demand_json)
        
        # Get all products by code
        product_obj = self.env['product.product']
        products_by_code = {}
        for demand_item in demand_data:
            product_code = demand_item.get('product_code')
            if product_code not in products_by_code:
                products = product_obj.search([('default_code', '=', product_code)], limit=1)
                if products:
                    products_by_code[product_code] = products[0]
        
        # Collect work centers and their operations from BoMs
        workcenter_data = defaultdict(lambda: {
            'name': '',
            'calendar_id': False,
            'operations': []
        })
        
        bom_obj = self.env['mrp.bom']
        for product_code, product in products_by_code.items():
            boms = bom_obj.search([('product_id', '=', product.id)], limit=1)
            if not boms:
                # Try to find by product template
                boms = bom_obj.search([('product_tmpl_id', '=', product.product_tmpl_id.id)], limit=1)
            
            for bom in boms:
                # Get operations from routing
                if bom.operation_ids:
                    for operation in bom.operation_ids:
                        if operation.workcenter_id:
                            wc = operation.workcenter_id
                            if wc.id not in workcenter_data:
                                workcenter_data[wc.id]['name'] = wc.name
                                workcenter_data[wc.id]['calendar_id'] = wc.resource_calendar_id.id if wc.resource_calendar_id else False
                            workcenter_data[wc.id]['operations'].append({
                                'operation': operation,
                                'product': product,
                                'time_cycle': operation.time_cycle or 1.0,
                            })
                elif bom.routing_id and bom.routing_id.operation_ids:
                    # Use routing operations
                    for operation in bom.routing_id.operation_ids:
                        if operation.workcenter_id:
                            wc = operation.workcenter_id
                            if wc.id not in workcenter_data:
                                workcenter_data[wc.id]['name'] = wc.name
                                workcenter_data[wc.id]['calendar_id'] = wc.resource_calendar_id.id if wc.resource_calendar_id else False
                            workcenter_data[wc.id]['operations'].append({
                                'operation': operation,
                                'product': product,
                                'time_cycle': operation.time_cycle or 1.0,
                            })
                else:
                    # If no routing, use default workcenter
                    wc = self.env['mrp.workcenter'].search([], limit=1)
                    if wc:
                        if wc.id not in workcenter_data:
                            workcenter_data[wc.id]['name'] = wc.name
                            workcenter_data[wc.id]['calendar_id'] = wc.resource_calendar_id.id if wc.resource_calendar_id else False
                        workcenter_data[wc.id]['operations'].append({
                            'operation': False,
                            'product': product,
                            'time_cycle': 1.0,
                        })
        
        # Calculate required and available hours by interval
        result = defaultdict(lambda: {
            'workcenters': defaultdict(lambda: {
                'required_hours': 0.0,
                'available_hours': 0.0,
                'utilization': 0.0,
            })
        })
        
        # Track which intervals have been calculated for available hours
        calculated_intervals = defaultdict(set)
        
        calendar_obj = self.env['resource.calendar']
        
        for demand_item in demand_data:
            date_str = demand_item.get('date')
            product_code = demand_item.get('product_code')
            qty = demand_item.get('qty', 0)
            
            if product_code not in products_by_code:
                continue
            
            product = products_by_code[product_code]
            date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
            
            # Determine interval key
            if interval_type == 'week':
                # Get week number
                week_num = date_obj.isocalendar()[1]
                interval_key = f"{date_obj.year}-W{week_num:02d}"
            else:  # month
                interval_key = f"{date_obj.year}-{date_obj.month:02d}"
            
            # Find work centers for this product
            for wc_id, wc_info in workcenter_data.items():
                for op_info in wc_info['operations']:
                    if op_info['product'].id == product.id:
                        # Calculate required hours
                        time_cycle = op_info['time_cycle']
                        required_hours = qty * time_cycle
                        result[interval_key]['workcenters'][wc_id]['required_hours'] += required_hours
                        
                        # Calculate available hours (only once per interval-workcenter combination)
                        interval_wc_key = f"{interval_key}_{wc_id}"
                        if interval_wc_key not in calculated_intervals[interval_key]:
                            calendar_id = wc_info['calendar_id']
                            if calendar_id:
                                calendar = calendar_obj.browse(calendar_id)
                                # Calculate available hours for the interval
                                if interval_type == 'week':
                                    # Get start and end of week (Monday to Sunday)
                                    days_since_monday = (date_obj.weekday() + 1) % 7
                                    if days_since_monday == 0:
                                        days_since_monday = 7
                                    week_start = date_obj - timedelta(days=days_since_monday - 1)
                                    week_end = week_start + timedelta(days=6)
                                    dt_start = datetime.combine(week_start, datetime.min.time())
                                    dt_end = datetime.combine(week_end, datetime.max.time())
                                    available_hours = calendar.get_work_hours_count(dt_start, dt_end)
                                else:  # month
                                    month_start = date_obj.replace(day=1)
                                    if date_obj.month == 12:
                                        month_end = date_obj.replace(year=date_obj.year + 1, month=1, day=1) - timedelta(days=1)
                                    else:
                                        month_end = date_obj.replace(month=date_obj.month + 1, day=1) - timedelta(days=1)
                                    dt_start = datetime.combine(month_start, datetime.min.time())
                                    dt_end = datetime.combine(month_end, datetime.max.time())
                                    available_hours = calendar.get_work_hours_count(dt_start, dt_end)
                            else:
                                # Default: 40 hours per week or 160 hours per month
                                available_hours = 40.0 if interval_type == 'week' else 160.0
                            
                            result[interval_key]['workcenters'][wc_id]['available_hours'] = available_hours
                            calculated_intervals[interval_key].add(interval_wc_key)
        
        # Calculate utilization percentage
        final_result = []
        for interval_key in sorted(result.keys()):
            interval_data = {
                'interval': interval_key,
                'workcenters': []
            }
            
            for wc_id, wc_data in result[interval_key]['workcenters'].items():
                wc = self.env['mrp.workcenter'].browse(wc_id)
                available = wc_data['available_hours']
                required = wc_data['required_hours']
                utilization = (required / available * 100) if available > 0 else 0
                
                interval_data['workcenters'].append({
                    'workcenter_id': wc_id,
                    'workcenter_name': workcenter_data[wc_id]['name'],
                    'required_hours': round(required, 2),
                    'available_hours': round(available, 2),
                    'utilization': round(utilization, 2),
                    'is_overload': utilization > 100,
                })
            
            final_result.append(interval_data)
        
        return {
            'date_from': str(date_from),
            'date_to': str(date_to),
            'interval_type': interval_type,
            'data': final_result,
        }
