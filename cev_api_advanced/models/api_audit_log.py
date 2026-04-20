# -*- coding: utf-8 -*-
"""
API Audit Log Model - Log tất cả API calls

Model này lưu trữ log của tất cả API requests để audit và security monitoring.
"""

from odoo import api, fields, models


class ApiAuditLog(models.Model):
    _name = 'api.audit.log'
    _description = 'API Audit Log'
    _order = 'create_date desc'
    _rec_name = 'endpoint'

    # Request info
    endpoint = fields.Char(string='Endpoint', required=True, index=True)
    method = fields.Char(string='HTTP Method', required=True, index=True)
    ip_address = fields.Char(string='IP Address', index=True)
    user_agent = fields.Text(string='User Agent')
    user_id = fields.Many2one('res.users', string='User', index=True)
    
    # Authentication
    auth_method = fields.Char(string='Auth Method', index=True)
    auth_token_id = fields.Many2one('api.token', string='Token')
    
    # Request/Response
    request_params = fields.Text(string='Request Parameters')
    request_body = fields.Text(string='Request Body')
    response_status = fields.Integer(string='Response Status', index=True)
    response_body = fields.Text(string='Response Body')
    response_time_ms = fields.Float(string='Response Time (ms)')
    
    # Errors
    error_message = fields.Text(string='Error Message')
    error_traceback = fields.Text(string='Error Traceback')
    
    # Metadata
    timestamp = fields.Datetime(string='Timestamp', default=fields.Datetime.now, index=True)
    duration_ms = fields.Float(string='Duration (ms)')
    
    # Security flags
    is_suspicious = fields.Boolean(string='Suspicious', default=False, index=True)
    suspicious_reason = fields.Text(string='Suspicious Reason')
    blocked = fields.Boolean(string='Blocked', default=False, index=True)
    block_reason = fields.Text(string='Block Reason')

    @api.model
    def log_request(self, endpoint, method, user_id=None, auth_method=None, 
                    ip_address=None, user_agent=None, request_params=None, 
                    request_body=None, response_status=None, response_body=None,
                    error_message=None, error_traceback=None, duration_ms=None,
                    auth_token_id=None):
        """
        Log một API request
        
        :return: api.audit.log record
        """
        return self.create({
            'endpoint': endpoint,
            'method': method,
            'user_id': user_id,
            'auth_method': auth_method,
            'ip_address': ip_address,
            'user_agent': user_agent,
            'request_params': request_params,
            'request_body': request_body,
            'response_status': response_status,
            'response_body': response_body,
            'error_message': error_message,
            'error_traceback': error_traceback,
            'duration_ms': duration_ms,
            'auth_token_id': auth_token_id,
        })

    @api.model
    def check_rate_limit(self, user_id, ip_address, endpoint):
        """
        Check rate limit dựa trên audit logs
        
        :param user_id: User ID
        :param ip_address: IP address
        :param endpoint: API endpoint
        :return: (allowed, reason)
        """
        # Lấy config từ system parameters
        max_requests_per_minute = int(self.env['ir.config_parameter'].sudo().get_param(
            'api.advanced.rate_limit_per_minute', '100'
        ))
        max_requests_per_hour = int(self.env['ir.config_parameter'].sudo().get_param(
            'api.advanced.rate_limit_per_hour', '1000'
        ))
        
        now = fields.Datetime.now()
        from datetime import timedelta
        one_minute_ago = now - timedelta(minutes=1)
        one_hour_ago = now - timedelta(hours=1)
        
        # Count requests trong 1 phút
        recent_count = self.search_count([
            ('user_id', '=', user_id),
            ('ip_address', '=', ip_address),
            ('endpoint', '=', endpoint),
            ('timestamp', '>=', one_minute_ago),
            ('blocked', '=', False),
        ])
        
        if recent_count >= max_requests_per_minute:
            return False, f'Rate limit exceeded: {recent_count} requests in the last minute'
        
        # Count requests trong 1 giờ
        hourly_count = self.search_count([
            ('user_id', '=', user_id),
            ('ip_address', '=', ip_address),
            ('timestamp', '>=', one_hour_ago),
            ('blocked', '=', False),
        ])
        
        if hourly_count >= max_requests_per_hour:
            return False, f'Rate limit exceeded: {hourly_count} requests in the last hour'
        
        return True, None

    @api.model
    def detect_suspicious_activity(self, user_id, ip_address, endpoint):
        """
        Detect suspicious activity dựa trên patterns
        
        :return: (is_suspicious, reason)
        """
        # Check for multiple failed requests
        now = fields.Datetime.now()
        five_minutes_ago = now - fields.timedelta(minutes=5)
        
        failed_requests = self.search_count([
            ('user_id', '=', user_id),
            ('ip_address', '=', ip_address),
            ('timestamp', '>=', five_minutes_ago),
            ('response_status', 'in', [401, 403, 404, 500]),
        ])
        
        if failed_requests >= 10:
            return True, f'{failed_requests} failed requests in the last 5 minutes'
        
        return False, None

    @api.model
    def cleanup_old_logs(self, days=90):
        """Cleanup logs cũ hơn X days (có thể gọi từ cron)"""
        from datetime import timedelta
        cutoff_date = fields.Datetime.now() - timedelta(days=days)
        old_logs = self.search([('timestamp', '<', cutoff_date)])
        count = len(old_logs)
        old_logs.unlink()
        return count

