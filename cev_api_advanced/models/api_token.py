# -*- coding: utf-8 -*-
"""
API Token Model - Quản lý Refresh Tokens

Model này lưu trữ refresh tokens và access tokens để hỗ trợ token rotation.
"""

import secrets
import hashlib
from datetime import datetime, timedelta

from odoo import api, fields, models
from odoo.exceptions import ValidationError, AccessDenied


class ApiToken(models.Model):
    _name = 'api.token'
    _description = 'API Token'
    _order = 'create_date desc'

    name = fields.Char(string='Token Name', required=True)
    user_id = fields.Many2one('res.users', string='User', required=True, ondelete='cascade')
    access_token = fields.Char(string='Access Token (JWT)', readonly=True)
    refresh_token = fields.Char(string='Refresh Token', readonly=True, index=True)
    refresh_token_hash = fields.Char(string='Refresh Token Hash', readonly=True, index=True)
    expires_at = fields.Datetime(string='Expires At', required=True)
    refresh_expires_at = fields.Datetime(string='Refresh Expires At', required=True)
    last_used_at = fields.Datetime(string='Last Used At')
    ip_address = fields.Char(string='IP Address')
    user_agent = fields.Text(string='User Agent')
    is_revoked = fields.Boolean(string='Revoked', default=False, index=True)
    revoked_at = fields.Datetime(string='Revoked At')
    revoked_reason = fields.Text(string='Revocation Reason')
    
    # Token rotation
    parent_token_id = fields.Many2one('api.token', string='Parent Token', ondelete='cascade')
    child_token_ids = fields.One2many('api.token', 'parent_token_id', string='Child Tokens')
    rotation_count = fields.Integer(string='Rotation Count', default=0)
    
    # Security
    allowed_ips = fields.Text(
        string='Allowed IPs',
        help='Comma-separated list of allowed IP addresses. Empty means all IPs allowed.'
    )

    _sql_constraints = [
        ('refresh_token_hash_uniq', 'unique(refresh_token_hash)', 'Refresh token must be unique!'),
    ]

    @api.model
    def generate_refresh_token(self):
        """Generate a secure random refresh token"""
        return secrets.token_urlsafe(64)

    @api.model
    def hash_token(self, token):
        """Hash token để lưu trữ an toàn"""
        return hashlib.sha256(token.encode()).hexdigest()

    @api.model
    def create_token(self, user_id, access_token, expires_in=3600, refresh_expires_in=86400 * 30, ip_address=None, user_agent=None, allowed_ips=None):
        """
        Tạo mới access token và refresh token
        
        :param user_id: User ID
        :param access_token: JWT access token
        :param expires_in: Access token expiration (seconds)
        :param refresh_expires_in: Refresh token expiration (seconds)
        :param ip_address: IP address của client
        :param user_agent: User agent của client
        :param allowed_ips: Danh sách IP được phép
        :return: api.token record
        """
        refresh_token = self.generate_refresh_token()
        refresh_token_hash = self.hash_token(refresh_token)
        
        now = fields.Datetime.now()
        expires_at = now + timedelta(seconds=expires_in)
        refresh_expires_at = now + timedelta(seconds=refresh_expires_in)
        
        token = self.create({
            'name': f'Token for {self.env["res.users"].browse(user_id).name}',
            'user_id': user_id,
            'access_token': access_token,
            'refresh_token': refresh_token,  # Lưu plain text để trả về cho client
            'refresh_token_hash': refresh_token_hash,  # Lưu hash để so sánh
            'expires_at': expires_at,
            'refresh_expires_at': refresh_expires_at,
            'ip_address': ip_address,
            'user_agent': user_agent,
            'allowed_ips': allowed_ips,
        })
        
        return token

    @api.model
    def validate_refresh_token(self, refresh_token, ip_address=None):
        """
        Validate refresh token và trả về token record
        
        :param refresh_token: Refresh token string
        :param ip_address: IP address của request (để check whitelist)
        :return: api.token record hoặc raise AccessDenied
        """
        refresh_token_hash = self.hash_token(refresh_token)
        
        token = self.search([
            ('refresh_token_hash', '=', refresh_token_hash),
            ('is_revoked', '=', False),
        ], limit=1)
        
        if not token:
            raise AccessDenied('Invalid refresh token')
        
        # Check expiration
        if fields.Datetime.now() > token.refresh_expires_at:
            token.write({'is_revoked': True, 'revoked_at': fields.Datetime.now(), 'revoked_reason': 'Expired'})
            raise AccessDenied('Refresh token expired')
        
        # Check IP whitelist
        if token.allowed_ips and ip_address:
            allowed_ips = [ip.strip() for ip in token.allowed_ips.split(',')]
            if ip_address not in allowed_ips:
                raise AccessDenied('IP address not allowed')
        
        # Update last used
        token.write({'last_used_at': fields.Datetime.now()})
        
        return token

    def rotate_token(self, new_access_token, expires_in=3600):
        """
        Xoay token - Tạo token mới và revoke token cũ
        
        :param new_access_token: JWT access token mới
        :param expires_in: Expiration time cho access token mới
        :return: api.token record mới
        """
        # Revoke token cũ
        self.write({
            'is_revoked': True,
            'revoked_at': fields.Datetime.now(),
            'revoked_reason': 'Rotated',
        })
        
        # Tạo token mới
        new_refresh_token = self.generate_refresh_token()
        refresh_token_hash = self.hash_token(new_refresh_token)
        
        now = fields.Datetime.now()
        expires_at = now + timedelta(seconds=expires_in)
        
        new_token = self.create({
            'name': f'Rotated token for {self.user_id.name}',
            'user_id': self.user_id.id,
            'access_token': new_access_token,
            'refresh_token': new_refresh_token,
            'refresh_token_hash': refresh_token_hash,
            'expires_at': expires_at,
            'refresh_expires_at': self.refresh_expires_at,  # Giữ nguyên refresh expiration
            'ip_address': self.ip_address,
            'user_agent': self.user_agent,
            'allowed_ips': self.allowed_ips,
            'parent_token_id': self.id,
            'rotation_count': self.rotation_count + 1,
        })
        
        return new_token

    def revoke(self, reason=None):
        """Revoke token"""
        self.write({
            'is_revoked': True,
            'revoked_at': fields.Datetime.now(),
            'revoked_reason': reason or 'Manually revoked',
        })
        
        # Revoke tất cả child tokens
        if self.child_token_ids:
            self.child_token_ids.revoke('Parent token revoked')

    @api.model
    def cleanup_expired_tokens(self):
        """Cleanup expired tokens (có thể gọi từ cron)"""
        expired = self.search([
            ('refresh_expires_at', '<', fields.Datetime.now()),
            ('is_revoked', '=', False),
        ])
        if expired:
            expired.write({
                'is_revoked': True,
                'revoked_at': fields.Datetime.now(),
                'revoked_reason': 'Expired (cleanup)',
            })
        return len(expired)

