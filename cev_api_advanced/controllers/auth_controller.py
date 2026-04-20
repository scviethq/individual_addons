# -*- coding: utf-8 -*-
"""
Advanced Authentication Controller

Cung cấp các endpoints cho:
- Refresh token mechanism
- Token rotation
- Token management
"""

import jwt
import datetime
from calendar import timegm

from odoo import http
from odoo.http import request
from odoo.exceptions import AccessDenied, ValidationError


class AuthAdvancedController(http.Controller):
    """
    Advanced Authentication Controller
    """
    
    @http.route('/api/v2/auth/token', type='json', auth='oauth', methods=['POST'], csrf=False, cors='*')
    def create_token(self, validator_name='api_keycloak', expires_in=3600, refresh_expires_in=86400*30):
        """
        Tạo access token và refresh token từ OAuth token
        
        Request body:
        {
            "validator_name": "api_keycloak",  # Optional
            "expires_in": 3600,                 # Optional, default 1 hour
            "refresh_expires_in": 2592000      # Optional, default 30 days
        }
        
        Response:
        {
            "access_token": "jwt_token_here",
            "refresh_token": "refresh_token_here",
            "token_type": "Bearer",
            "expires_in": 3600,
            "refresh_expires_in": 2592000
        }
        """
        user = request.env.user
        ip_address = request.httprequest.environ.get('REMOTE_ADDR')
        user_agent = request.httprequest.environ.get('HTTP_USER_AGENT')
        
        # Lấy JWT validator
        validator = request.env['auth.jwt.validator'].sudo().search([
            ('name', '=', validator_name)
        ], limit=1)
        
        if not validator:
            return request.make_json_response({
                'error': 'JWT validator not found',
                'code': 'VALIDATOR_NOT_FOUND'
            }, status=404)
        
        # Tạo JWT payload
        payload = {
            'sub': str(user.id),
            'email': user.email or '',
            'name': user.name,
            'login': user.login,
        }
        
        # Thêm expiration, audience, issuer
        payload['exp'] = timegm(datetime.datetime.utcnow().utctimetuple()) + expires_in
        payload['aud'] = validator.audience
        payload['iss'] = validator.issuer
        
        # Encode JWT token
        if validator.signature_type == 'secret':
            access_token = jwt.encode(
                payload,
                validator.secret_key,
                algorithm=validator.secret_algorithm
            )
        else:
            return request.make_json_response({
                'error': 'Public key signature not supported',
                'code': 'UNSUPPORTED_SIGNATURE_TYPE'
            }, status=400)
        
        # Tạo refresh token
        token_record = request.env['api.token'].create_token(
            user_id=user.id,
            access_token=access_token,
            expires_in=expires_in,
            refresh_expires_in=refresh_expires_in,
            ip_address=ip_address,
            user_agent=user_agent,
            allowed_ips=user.api_ip_whitelist,
        )
        
        return {
            'access_token': access_token,
            'refresh_token': token_record.refresh_token,
            'token_type': 'Bearer',
            'expires_in': expires_in,
            'refresh_expires_in': refresh_expires_in,
        }
    
    @http.route('/api/v2/auth/refresh', type='json', auth='none', methods=['POST'], csrf=False, cors='*')
    def refresh_token(self, refresh_token, validator_name='api_keycloak', expires_in=3600):
        """
        Refresh access token bằng refresh token
        
        Request body:
        {
            "refresh_token": "refresh_token_here",
            "validator_name": "api_keycloak",  # Optional
            "expires_in": 3600                  # Optional
        }
        
        Response:
        {
            "access_token": "new_jwt_token",
            "refresh_token": "new_refresh_token",  # Nếu rotate token
            "token_type": "Bearer",
            "expires_in": 3600
        }
        """
        ip_address = request.httprequest.environ.get('REMOTE_ADDR')
        
        # Validate refresh token
        try:
            token_record = request.env['api.token'].sudo().validate_refresh_token(
                refresh_token, ip_address
            )
        except AccessDenied as e:
            return request.make_json_response({
                'error': str(e),
                'code': 'INVALID_REFRESH_TOKEN'
            }, status=401)
        
        user = token_record.user_id
        
        # Lấy JWT validator
        validator = request.env['auth.jwt.validator'].sudo().search([
            ('name', '=', validator_name)
        ], limit=1)
        
        if not validator:
            return request.make_json_response({
                'error': 'JWT validator not found',
                'code': 'VALIDATOR_NOT_FOUND'
            }, status=404)
        
        # Tạo JWT payload mới
        payload = {
            'sub': str(user.id),
            'email': user.email or '',
            'name': user.name,
            'login': user.login,
        }
        
        payload['exp'] = timegm(datetime.datetime.utcnow().utctimetuple()) + expires_in
        payload['aud'] = validator.audience
        payload['iss'] = validator.issuer
        
        # Encode JWT token mới
        if validator.signature_type == 'secret':
            new_access_token = jwt.encode(
                payload,
                validator.secret_key,
                algorithm=validator.secret_algorithm
            )
        else:
            return request.make_json_response({
                'error': 'Public key signature not supported',
                'code': 'UNSUPPORTED_SIGNATURE_TYPE'
            }, status=400)
        
        # Check nếu cần rotate token (dựa trên rotation policy)
        rotate_token = request.env['ir.config_parameter'].sudo().get_param(
            'api.advanced.rotate_token_on_refresh', 'False'
        ) == 'True'
        
        if rotate_token:
            # Rotate token - tạo refresh token mới
            new_token_record = token_record.rotate_token(new_access_token, expires_in)
            return {
                'access_token': new_access_token,
                'refresh_token': new_token_record.refresh_token,
                'token_type': 'Bearer',
                'expires_in': expires_in,
            }
        else:
            # Chỉ update access token, giữ nguyên refresh token
            token_record.write({'access_token': new_access_token})
            return {
                'access_token': new_access_token,
                'token_type': 'Bearer',
                'expires_in': expires_in,
            }
    
    @http.route('/api/v2/auth/revoke', type='json', auth='jwt_api_keycloak', methods=['POST'], csrf=False, cors='*')
    def revoke_token(self, refresh_token=None, token_id=None):
        """
        Revoke token(s)
        
        Request body:
        {
            "refresh_token": "refresh_token_here",  # Optional - revoke specific token
            "token_id": 123                          # Optional - revoke by ID
            # Nếu không có cả hai, revoke tất cả tokens của user hiện tại
        }
        
        Response:
        {
            "message": "Token(s) revoked successfully",
            "revoked_count": 1
        }
        """
        user = request.env.user
        
        if refresh_token:
            # Revoke specific token by refresh token
            token_record = request.env['api.token'].sudo().search([
                ('refresh_token', '=', refresh_token),
                ('user_id', '=', user.id),
            ], limit=1)
            if token_record:
                token_record.revoke('Revoked by user')
                return {'message': 'Token revoked successfully', 'revoked_count': 1}
            else:
                return request.make_json_response({
                    'error': 'Token not found',
                    'code': 'TOKEN_NOT_FOUND'
                }, status=404)
        elif token_id:
            # Revoke by ID
            token_record = request.env['api.token'].sudo().browse(token_id)
            if token_record.user_id != user:
                return request.make_json_response({
                    'error': 'Unauthorized',
                    'code': 'UNAUTHORIZED'
                }, status=403)
            token_record.revoke('Revoked by user')
            return {'message': 'Token revoked successfully', 'revoked_count': 1}
        else:
            # Revoke all tokens của user
            revoked_count = user.revoke_all_tokens('Revoked by user')
            return {'message': f'{revoked_count} token(s) revoked successfully', 'revoked_count': revoked_count}
    
    @http.route('/api/v2/auth/tokens', type='json', auth='jwt_api_keycloak', methods=['GET'], csrf=False, cors='*')
    def list_tokens(self):
        """
        List tất cả tokens của user hiện tại
        
        Response:
        {
            "tokens": [
                {
                    "id": 1,
                    "name": "Token for User Name",
                    "created_at": "2024-01-01T00:00:00",
                    "expires_at": "2024-01-01T01:00:00",
                    "last_used_at": "2024-01-01T00:30:00",
                    "ip_address": "192.168.1.1",
                    "is_revoked": false
                }
            ]
        }
        """
        user = request.env.user
        tokens = request.env['api.token'].sudo().search([
            ('user_id', '=', user.id)
        ], order='create_date desc')
        
        return {
            'tokens': [{
                'id': t.id,
                'name': t.name,
                'created_at': t.create_date.isoformat() if t.create_date else None,
                'expires_at': t.expires_at.isoformat() if t.expires_at else None,
                'refresh_expires_at': t.refresh_expires_at.isoformat() if t.refresh_expires_at else None,
                'last_used_at': t.last_used_at.isoformat() if t.last_used_at else None,
                'ip_address': t.ip_address,
                'is_revoked': t.is_revoked,
                'rotation_count': t.rotation_count,
            } for t in tokens]
        }
    
    @http.route('/api/v2/auth/userinfo', type='http', auth='jwt_api_keycloak', methods=['GET'], csrf=False, cors='*')
    def userinfo(self):
        """
        Lấy thông tin user hiện tại
        
        Response:
        {
            "sub": "1",
            "id": 1,
            "name": "User Name",
            "email": "user@example.com",
            "login": "user@example.com"
        }
        """
        user = request.env.user
        return request.make_json_response({
            'sub': str(user.id),
            'id': user.id,
            'name': user.name,
            'email': user.email or '',
            'login': user.login,
        })

