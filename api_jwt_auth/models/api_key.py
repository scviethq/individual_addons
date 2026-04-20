# -*- coding: utf-8 -*-
"""
API Key Model - Manage Public/Secret API Keys

This model stores user API keys for authenticating API requests.
Secret keys are securely hashed before being stored in the database.
"""

import secrets
import hashlib
from datetime import datetime, timedelta

from odoo import api, fields, models
from odoo.exceptions import ValidationError

try:
    import bcrypt
    HAS_BCRYPT = True
except ImportError:
    HAS_BCRYPT = False
    from werkzeug.security import generate_password_hash, check_password_hash


class ApiKey(models.Model):
    _name = 'api.key'
    _description = 'API Key'
    _inherit = ['mail.thread']
    _order = 'create_date desc'
    _rec_name = 'public_key'

    name = fields.Char(
        string='Key Name',
        required=True,
        help='(EX: "Production API Key", "Mobile App Key")'
    )
    user_id = fields.Many2one(
        'res.users',
        string='User',
        required=True,
        ondelete='cascade',
        default=lambda self: self.env.user
    )
    public_key = fields.Char(
        string='Public Key',
        readonly=True,
        copy=False,
        index=True,
        help='Public key could share'
    )
    hashed_secret_key = fields.Char(
        string='Hashed Secret Key',
        readonly=True,
        copy=False
    )
    secret_key_plain = fields.Char(
        string='Secret Key (Plain)',
        readonly=True,
        copy=False
    )
    expiration_date = fields.Date(
        string='Expiration Date',
        help='API key expiration date. Leave blank if unlimited.'
    )
    is_active = fields.Boolean(
        string='Active',
        default=True,
        help='Only active API keys can be used'
    )
    last_used_at = fields.Datetime(
        string='Last Used At',
        readonly=True,
        help='The last time this API key was used'
    )
    usage_count = fields.Integer(
        string='Usage Count',
        default=0,
        readonly=True,
        help='Number of times API key has been used'
    )
    refresh_token = fields.Char(
        string='Refresh Token',
        readonly=True,
        copy=False,
        index=True,
        help='Refresh token to get a new JWT without resending API keys'
    )
    refresh_token_hash = fields.Char(
        string='Refresh Token Hash',
        readonly=True,
        copy=False,
        help='Hash of the refresh token for security'
    )
    refresh_expires_at = fields.Datetime(
        string='Refresh Token Expires At',
        readonly=True,
        help='Refresh token expiration datetime (usually 30 days)'
    )
    note = fields.Text(
        string='Note',
        help='Notes about this API key'
    )

    _sql_constraints = [
        ('public_key_uniq', 'unique(public_key)', 'Public key must be unique!'),
    ]

    @api.model
    def generate_key_pair(self):
        """
        Generate a secure public/secret key pair
        
        :return: tuple (public_key, secret_key)
        """
        # Generate public key: 32 bytes base64url encoded
        public_key = secrets.token_urlsafe(32)
        
        # Generate secret key: 64 bytes base64url encoded (longer for better security)
        secret_key = secrets.token_urlsafe(64)
        
        return public_key, secret_key

    @api.model
    def generate_refresh_token(self):
        """
        Generate a secure refresh token
        
        :return: refresh_token string
        """
        return secrets.token_urlsafe(64)

    @api.model
    def hash_secret_key(self, secret_key):
        """
        Hash the secret key using bcrypt or werkzeug.security
        
        :param secret_key: Secret key in plain text
        :return: Hashed secret key
        """
        if HAS_BCRYPT:
            # Use bcrypt with automatic salt
            salt = bcrypt.gensalt(rounds=12)
            hashed = bcrypt.hashpw(secret_key.encode('utf-8'), salt)
            return hashed.decode('utf-8')
        else:
            # Use werkzeug.security (included with Odoo)
            return generate_password_hash(secret_key)

    @api.model
    def verify_secret_key(self, secret_key, hashed_secret_key):
        """
        Verify the secret key against the hashed secret key
        
        :param secret_key: Secret key in plain text (from user)
        :param hashed_secret_key: Hashed secret key from database
        :return: True if match, False otherwise
        """
        if HAS_BCRYPT:
            try:
                return bcrypt.checkpw(secret_key.encode('utf-8'), hashed_secret_key.encode('utf-8'))
            except Exception:
                return False
        else:
            return check_password_hash(hashed_secret_key, secret_key)

    @api.model
    def create(self, vals):
        """
        Override create to automatically generate key pair and hash secret key
        """
        # Always auto-generate public_key and secret_key if missing
        # (to allow creation from UI without required=True)
        if not vals.get('public_key') or not vals.get('secret_key_plain'):
            public_key, secret_key = self.generate_key_pair()
            vals['public_key'] = public_key
            vals['secret_key_plain'] = secret_key
        
        # Temporarily store secret_key_plain for display (will be cleared later)
        secret_key_plain = vals.get('secret_key_plain')
        
        # Hash secret key before saving (must exist)
        if not secret_key_plain:
            raise ValidationError('Cannot create API key: Secret key not generated.')
        
        vals['hashed_secret_key'] = self.hash_secret_key(secret_key_plain)
        
        # Ensure public_key always exists
        if not vals.get('public_key'):
            raise ValidationError('Cannot create API key: Public key not generated.')
        
        # Generate refresh token (30 days)
        refresh_token = self.generate_refresh_token()
        refresh_token_hash = self.hash_secret_key(refresh_token)
        from datetime import timedelta
        refresh_expires_at = fields.Datetime.now() + timedelta(days=30)
        vals['refresh_token'] = refresh_token  # Store plain for client to receive
        vals['refresh_token_hash'] = refresh_token_hash  # Store hash for verification
        vals['refresh_expires_at'] = refresh_expires_at
        
        # If name missing, auto-generate default name
        if 'name' not in vals or not vals.get('name'):
            user_name = self.env['res.users'].browse(vals.get('user_id', self.env.user.id)).name
            vals['name'] = f'API Key for {user_name}'
        
        # Create record with secret_key_plain for one-time display
        record = super(ApiKey, self).create(vals)
        
        # Keep secret_key_plain on the record to display on the form (will be cleared after reload/close)
        # Note: secret_key_plain is stored temporarily; will be cleared by action_clear_secret_key or automatically
        return record

    def write(self, vals):
        """
        Override write to prevent editing public_key and hashed_secret_key
        """
        # Do not allow editing of public_key and hashed_secret_key
        if 'public_key' in vals or 'hashed_secret_key' in vals:
            raise ValidationError('Cannot edit public key or secret key. Please generate a new API key.')
        
        return super(ApiKey, self).write(vals)

    @api.model
    def validate_api_key(self, public_key, secret_key):
        """
        Validate a public/secret key pair
        
        :param public_key: Public key from request
        :param secret_key: Secret key from request
        :return: api.key record if valid, None if not
        """
        # Find API key by public_key
        api_key = self.search([
            ('public_key', '=', public_key),
            ('is_active', '=', True),
        ], limit=1)
        
        if not api_key:
            return None
        
        # Check expiration date
        if api_key.expiration_date and api_key.expiration_date < fields.Date.today():
            return None
        
        # Verify secret key
        if not self.verify_secret_key(secret_key, api_key.hashed_secret_key):
            return None
        
        # Update last_used_at and usage_count
        api_key.write({
            'last_used_at': fields.Datetime.now(),
            'usage_count': api_key.usage_count + 1,
        })
        
        return api_key

    @api.model
    def validate_refresh_token(self, refresh_token):
        """
        Validate refresh token
        
        :param refresh_token: Refresh token from request
        :return: api.key record if valid, None if not
        """
        # Hash the refresh token before searching
        refresh_token_hash = self.hash_secret_key(refresh_token)
        
        # Find API key by refresh_token_hash
        api_key = self.search([
            ('refresh_token_hash', '=', refresh_token_hash),
            ('is_active', '=', True),
        ], limit=1)
        
        if not api_key:
            return None
        
        # Check API key expiration date
        if api_key.expiration_date and api_key.expiration_date < fields.Date.today():
            return None
        
        # Check refresh token expiration
        if api_key.refresh_expires_at and fields.Datetime.now() > api_key.refresh_expires_at:
            return None
        
        # Update last_used_at
        api_key.write({
            'last_used_at': fields.Datetime.now(),
        })
        
        return api_key

    def action_revoke(self):
        """Revoke this API key"""
        self.write({'is_active': False})
        return True

    def action_activate(self):
        """Reactivate this API key"""
        self.write({'is_active': True})
        return True

    def action_clear_secret_key(self):
        """
        Clear secret_key_plain after the user has saved it.
        This method should be called after the user copies the secret key.
        """
        self.write({'secret_key_plain': False})
        return True

    @api.model
    def _clear_old_secret_keys(self):
        """
        Cron job to clear old secret_key_plain values (if any).
        Can be called by a scheduled action.
        """
        # Remove secret_key_plain from records created more than 1 hour ago
        # (enough time for user to copy the secret key)
        from datetime import timedelta
        cutoff_time = fields.Datetime.now() - timedelta(hours=1)
        old_records = self.search([
            ('secret_key_plain', '!=', False),
            ('create_date', '<', cutoff_time),
        ])
        if old_records:
            old_records.write({'secret_key_plain': False})
        return len(old_records)
