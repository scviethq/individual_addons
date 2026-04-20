# -*- coding: utf-8 -*-

from odoo import http
from odoo.http import request
import logging

_logger = logging.getLogger(__name__)


class CumulativeLineChartController(http.Controller):
    """
    Controller providing generic RPC method to get data for cumulative chart.
    
    This method receives:
    - model: Model name to query
    - domain: Domain filter to filter data
    - mapping: Dictionary containing field mappings:
        {
            'date_field': 'date',
            'group_field': 'product_id',
            'group_label_field': 'product_id.name',
            'demand_field': 'demand_qty',
            'planned_field': 'planned_qty'
        }
    
    Returns normalized data:
    [
        {
            'group_id': 1,
            'group_label': 'Product A',
            'date': '2024-01-01',
            'demand_qty': 100.0,
            'planned_qty': 80.0
        },
        ...
    ]
    """

    @http.route('/web/cumulative_line_chart/get_data', type='json', auth='user')
    def get_cumulative_line_chart_data(self, model, domain=None, mapping=None):
        """
        Generic RPC method to get data for cumulative chart.
        
        :param model: Model name (string)
        :param domain: Domain filter (list, optional)
        :param mapping: Dictionary mapping fields (dict, required)
        :return: List of dictionaries containing normalized data
        """
        try:
            # Validate inputs
            if not model:
                return {'error': 'Model name is required'}
            
            if not mapping:
                return {'error': 'Mapping is required'}
            
            # Validate mapping fields
            required_fields = ['date_field', 'group_field', 'demand_field', 'planned_field']
            for field in required_fields:
                if field not in mapping:
                    return {'error': f'Missing required mapping field: {field}'}
            
            # Get model
            model_obj = request.env[model]
            
            # Build domain
            if domain is None:
                domain = []
            
            # Get fields to read
            fields_to_read = [
                mapping['date_field'],
                mapping['group_field'],
                mapping['demand_field'],
                mapping['planned_field'],
            ]
            
            # Add group_label_field if provided
            if 'group_label_field' in mapping and mapping['group_label_field']:
                # Extract field name from relation (e.g., 'product_id.name' -> 'product_id')
                group_label_field = mapping['group_label_field']
                if '.' in group_label_field:
                    group_relation_field = group_label_field.split('.')[0]
                    if group_relation_field not in fields_to_read:
                        fields_to_read.append(group_relation_field)
                else:
                    if group_label_field not in fields_to_read:
                        fields_to_read.append(group_label_field)
            
            # Read data
            records = model_obj.search_read(domain, fields_to_read)
            
            # Process and normalize data
            normalized_data = []
            for record in records:
                # Get date value
                date_value = record.get(mapping['date_field'])
                if not date_value:
                    continue
                
                # Get group value
                group_value = record.get(mapping['group_field'])
                if not group_value:
                    continue
                
                # Get group_id (handle both integer and tuple)
                if isinstance(group_value, (list, tuple)) and len(group_value) > 0:
                    group_id = group_value[0]
                    group_label = group_value[1] if len(group_value) > 1 else str(group_id)
                else:
                    group_id = group_value
                    group_label = str(group_id)
                
                # Get group_label from group_label_field if provided
                if 'group_label_field' in mapping and mapping['group_label_field']:
                    group_label_field = mapping['group_label_field']
                    if '.' in group_label_field:
                        # Relation field (e.g., 'product_id.name')
                        relation_field, related_field = group_label_field.split('.', 1)
                        relation_value = record.get(relation_field)
                        if isinstance(relation_value, (list, tuple)) and len(relation_value) > 1:
                            # Many2one field returns [id, name]
                            related_record = request.env[model_obj._fields[relation_field].comodel_name].browse(relation_value[0])
                            group_label = getattr(related_record, related_field, group_label)
                        elif isinstance(relation_value, (list, tuple)) and len(relation_value) > 0:
                            # Just ID, need to read related field
                            related_record = request.env[model_obj._fields[relation_field].comodel_name].browse(relation_value[0])
                            group_label = getattr(related_record, related_field, group_label)
                    else:
                        # Direct field
                        group_label = record.get(group_label_field, group_label)
                
                # Get quantity values
                demand_qty = float(record.get(mapping['demand_field'], 0) or 0)
                planned_qty = float(record.get(mapping['planned_field'], 0) or 0)
                
                # Normalize date format (ensure YYYY-MM-DD)
                if isinstance(date_value, str):
                    date_str = date_value[:10]  # Take first 10 characters (YYYY-MM-DD)
                else:
                    date_str = str(date_value)[:10]
                
                normalized_data.append({
                    'group_id': group_id,
                    'group_label': group_label,
                    'date': date_str,
                    'demand_qty': demand_qty,
                    'planned_qty': planned_qty,
                })
            
            return {'data': normalized_data}
            
        except KeyError as e:
            _logger.error(f"KeyError in get_cumulative_line_chart_data: {e}")
            return {'error': f'Invalid model or field: {str(e)}'}
        except Exception as e:
            _logger.error(f"Error in get_cumulative_line_chart_data: {e}", exc_info=True)
            return {'error': str(e)}
