# -*- coding: utf-8 -*-
"""
Extend res.users để thêm các tính năng liên quan đến API tokens
"""

from odoo import api, fields, models


class ResUsers(models.Model):
    _inherit = 'res.users'

    api_token_ids = fields.One2many('api.token', 'user_id', string='API Tokens')
    api_token_count = fields.Integer(string='Active Tokens', compute='_compute_api_token_count')
    api_audit_log_ids = fields.One2many('api.audit.log', 'user_id', string='API Audit Logs')
    
    # Security settings
    api_rate_limit_per_minute = fields.Integer(
        string='Rate Limit (per minute)',
        default=100,
        help='Maximum number of API requests per minute for this user'
    )
    api_rate_limit_per_hour = fields.Integer(
        string='Rate Limit (per hour)',
        default=1000,
        help='Maximum number of API requests per hour for this user'
    )
    api_ip_whitelist = fields.Text(
        string='IP Whitelist',
        help='Comma-separated list of allowed IP addresses. Empty means all IPs allowed.'
    )

    @api.depends('api_token_ids', 'api_token_ids.is_revoked')
    def _compute_api_token_count(self):
        for user in self:
            user.api_token_count = len(user.api_token_ids.filtered(lambda t: not t.is_revoked))

    def revoke_all_tokens(self, reason=None):
        """Revoke tất cả tokens của user"""
        active_tokens = self.api_token_ids.filtered(lambda t: not t.is_revoked)
        active_tokens.revoke(reason or 'Revoked by user')
        return len(active_tokens)

