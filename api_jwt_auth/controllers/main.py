# -*- coding: utf-8 -*-
"""
API JWT Authentication Controller

This controller provides endpoints to:
- Exchange API keys for JWT tokens
- Authenticate JWT tokens for other API endpoints
"""

import json
import logging
from functools import wraps
from datetime import datetime, timedelta

import jwt
from odoo import http
from odoo.http import request
from odoo.exceptions import AccessDenied, ValidationError

_logger = logging.getLogger(__name__)

# JWT Secret key - should be stored in ir.config_parameter in production
# For now, use a default secret key (should be changed in production)
DEFAULT_JWT_SECRET = 'change-this-secret-key-in-production'
DEFAULT_JWT_ALGORITHM = 'HS256'
DEFAULT_JWT_EXPIRATION_MINUTES = 15


def get_jwt_secret():
    """
    Get JWT secret key from ir.config_parameter or use default
    """
    try:
        secret = request.env['ir.config_parameter'].sudo().get_param(
            'api_jwt_auth.jwt_secret',
            DEFAULT_JWT_SECRET
        )
        return secret
    except Exception:
        return DEFAULT_JWT_SECRET


def get_jwt_expiration_minutes():
    """
    Get JWT expiration time in minutes from ir.config_parameter or use default
    """
    try:
        minutes = int(request.env['ir.config_parameter'].sudo().get_param(
            'api_jwt_auth.jwt_expiration_minutes',
            DEFAULT_JWT_EXPIRATION_MINUTES
        ))
        return minutes
    except Exception:
        return DEFAULT_JWT_EXPIRATION_MINUTES


def jwt_required(f):
    """
    Decorator to require JWT authentication for endpoint
    
    Usage: @jwt_required
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Get token from header Authorization: Bearer <token>
        auth_header = request.httprequest.headers.get('Authorization', '')
        
        if not auth_header.startswith('Bearer '):
            return request.make_json_response({
                'error': 'Unauthorized',
                'message': 'Missing or invalid Authorization header. Expected: Bearer <token>',
                'code': 'MISSING_TOKEN'
            }, status=401)
        
        token = auth_header.split(' ')[1] if len(auth_header.split(' ')) > 1 else None
        
        if not token:
            return request.make_json_response({
                'error': 'Unauthorized',
                'message': 'Token not provided',
                'code': 'MISSING_TOKEN'
            }, status=401)
        
        # Verify and decode JWT token
        try:
            secret = get_jwt_secret()
            payload = jwt.decode(token, secret, algorithms=[DEFAULT_JWT_ALGORITHM])
            
            # Store payload in request for endpoint to use
            request.jwt_payload = payload
            request.jwt_user_id = payload.get('user_id')
            request.jwt_public_key = payload.get('public_key')
            
        except jwt.ExpiredSignatureError:
            return request.make_json_response({
                'error': 'Unauthorized',
                'message': 'Token has expired',
                'code': 'TOKEN_EXPIRED'
            }, status=401)
        except jwt.InvalidTokenError as e:
            _logger.warning(f'Invalid JWT token: {str(e)}')
            return request.make_json_response({
                'error': 'Unauthorized',
                'message': 'Invalid token',
                'code': 'INVALID_TOKEN'
            }, status=401)
        except Exception as e:
            _logger.error(f'Error verifying JWT token: {str(e)}')
            return request.make_json_response({
                'error': 'Internal Server Error',
                'message': 'Error verifying token',
                'code': 'TOKEN_VERIFICATION_ERROR'
            }, status=500)
        
        # Call original function with verified JWT
        return f(*args, **kwargs)
    
    return decorated_function


class ApiJwtAuthController(http.Controller):
    """
    Controller to handle authentication and JWT tokens
    """

    @http.route('/api/v1/auth/token', type='http', auth='none', methods=['POST'], csrf=False, cors='*')
    def auth_token(self, **kwargs):
        """
        Endpoint to exchange API keys for JWT token
        
        Request body (JSON):
        {
            "public_key": "your-public-key",
            "secret_key": "your-secret-key"
        }
        
        Response (JSON):
        {
            "access_token": "jwt-token-here",
            "token_type": "Bearer",
            "expires_in": 900
        }
        """
        try:
            # Get JSON body from request
            if request.httprequest.content_type == 'application/json':
                try:
                    data = json.loads(request.httprequest.data.decode('utf-8'))
                except json.JSONDecodeError:
                    return request.make_json_response({
                        'error': 'Bad Request',
                        'message': 'Invalid JSON format',
                        'code': 'INVALID_JSON'
                    }, status=400)
            else:
                # Support form data
                data = kwargs
            
            public_key = data.get('public_key')
            secret_key = data.get('secret_key')
            
            if not public_key or not secret_key:
                return request.make_json_response({
                    'error': 'Bad Request',
                    'message': 'Missing public_key or secret_key',
                    'code': 'MISSING_CREDENTIALS'
                }, status=400)
            
            # Validate API key
            api_key = request.env['api.key'].sudo().validate_api_key(public_key, secret_key)
            
            if not api_key:
                return request.make_json_response({
                    'error': 'Unauthorized',
                    'message': 'Invalid API key or secret key',
                    'code': 'INVALID_API_KEY'
                }, status=401)
            
            # Create JWT token
            secret = get_jwt_secret()
            expiration_minutes = get_jwt_expiration_minutes()
            now = datetime.utcnow()
            expiration_time = now + timedelta(minutes=expiration_minutes)
            
            payload = {
                'user_id': api_key.user_id.id,
                'public_key': public_key,
                'exp': int(expiration_time.timestamp()),  # JWT requires timestamp (seconds since epoch)
                'iat': int(now.timestamp()),
                'api_key_id': api_key.id,
            }
            
            token = jwt.encode(payload, secret, algorithm=DEFAULT_JWT_ALGORITHM)
            
            # pyjwt 2.x returns string, but some older versions return bytes
            if isinstance(token, bytes):
                token = token.decode('utf-8')
            
            # Return token and refresh token
            return request.make_json_response({
                'access_token': token,
                'refresh_token': api_key.refresh_token,  # Return refresh token
                'token_type': 'Bearer',
                'expires_in': expiration_minutes * 60,  # seconds
                'expires_at': expiration_time.isoformat(),
                'refresh_expires_at': api_key.refresh_expires_at.isoformat() if api_key.refresh_expires_at else None,
            }, status=200)
            
        except Exception as e:
            _logger.error(f'Error in auth_token endpoint: {str(e)}', exc_info=True)
            return request.make_json_response({
                'error': 'Internal Server Error',
                'message': 'An error occurred while processing your request',
                'code': 'INTERNAL_ERROR'
            }, status=500)

    @http.route('/api/v1/auth/refresh', type='http', auth='none', methods=['POST'], csrf=False, cors='*')
    def refresh_token(self, **kwargs):
        """
        Endpoint to refresh JWT token using refresh token
        
        Request body (JSON):
        {
            "refresh_token": "your-refresh-token-here"
        }
        
        Response (JSON):
        {
            "access_token": "new-jwt-token-here",
            "token_type": "Bearer",
            "expires_in": 900
        }
        """
        try:
            # Get JSON body from request
            if request.httprequest.content_type == 'application/json':
                try:
                    data = json.loads(request.httprequest.data.decode('utf-8'))
                except json.JSONDecodeError:
                    return request.make_json_response({
                        'error': 'Bad Request',
                        'message': 'Invalid JSON format',
                        'code': 'INVALID_JSON'
                    }, status=400)
            else:
                data = kwargs
            
            refresh_token = data.get('refresh_token')
            
            if not refresh_token:
                return request.make_json_response({
                    'error': 'Bad Request',
                    'message': 'Missing refresh_token',
                    'code': 'MISSING_REFRESH_TOKEN'
                }, status=400)
            
            # Validate refresh token
            api_key = request.env['api.key'].sudo().validate_refresh_token(refresh_token)
            
            if not api_key:
                return request.make_json_response({
                    'error': 'Unauthorized',
                    'message': 'Invalid or expired refresh token',
                    'code': 'INVALID_REFRESH_TOKEN'
                }, status=401)
            
            # Create new JWT token
            secret = get_jwt_secret()
            expiration_minutes = get_jwt_expiration_minutes()
            now = datetime.utcnow()
            expiration_time = now + timedelta(minutes=expiration_minutes)
            
            payload = {
                'user_id': api_key.user_id.id,
                'public_key': api_key.public_key,
                'exp': int(expiration_time.timestamp()),
                'iat': int(now.timestamp()),
                'api_key_id': api_key.id,
            }
            
            token = jwt.encode(payload, secret, algorithm=DEFAULT_JWT_ALGORITHM)
            
            if isinstance(token, bytes):
                token = token.decode('utf-8')
            
            # Return new token (do not return a new refresh token, use the existing one)
            return request.make_json_response({
                'access_token': token,
                'token_type': 'Bearer',
                'expires_in': expiration_minutes * 60,
                'expires_at': expiration_time.isoformat(),
            }, status=200)
            
        except Exception as e:
            _logger.error(f'Error in refresh_token endpoint: {str(e)}', exc_info=True)
            return request.make_json_response({
                'error': 'Internal Server Error',
                'message': 'An error occurred while processing your request',
                'code': 'INTERNAL_ERROR'
            }, status=500)

    @http.route('/api/v1/data', type='http', auth='none', methods=['GET'], csrf=False, cors='*')
    @jwt_required
    def get_data(self, **kwargs):
        """
        Example endpoint that requires JWT authentication
        
        Headers:
        Authorization: Bearer <jwt-token>
        
        Response (JSON):
        {
            "data": [...],
            "user_id": 1,
            "public_key": "..."
        }
        """
        try:
            # Get information from JWT payload (already verified by decorator)
            user_id = request.jwt_user_id
            public_key = request.jwt_public_key
            
            # Get user for user information
            user = request.env['res.users'].sudo().browse(user_id)
            
            # Example: Return the user's list of partners
            # In practice, you can return any kind of data
            partners = request.env['res.partner'].sudo().search([
                ('user_id', '=', user_id)
            ], limit=10)
            
            data = {
                'user_id': user_id,
                'user_name': user.name,
                'public_key': public_key,
                'partners': [{
                    'id': p.id,
                    'name': p.name,
                    'email': p.email,
                } for p in partners],
                'message': 'This is a sample endpoint that requires JWT authentication',
            }
            
            return request.make_json_response(data, status=200)
            
        except Exception as e:
            _logger.error(f'Error in get_data endpoint: {str(e)}', exc_info=True)
            return request.make_json_response({
                'error': 'Internal Server Error',
                'message': 'An error occurred while processing your request',
                'code': 'INTERNAL_ERROR'
            }, status=500)
