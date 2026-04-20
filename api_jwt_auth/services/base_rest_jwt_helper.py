# -*- coding: utf-8 -*-
"""
Helper for using JWT authentication with the base_rest framework

There are 2 approaches:
1. Verify JWT in the method body (simple, no decorator required)
2. Create a custom authentication provider (more complex, but better)
"""

import jwt
import logging
from odoo.http import request
from odoo.exceptions import AccessDenied

_logger = logging.getLogger(__name__)

# Import from main controller
from odoo.addons.api_jwt_auth.controllers.main import (
    get_jwt_secret,
    DEFAULT_JWT_ALGORITHM
)


def verify_jwt_token():
    """
    Verify JWT token from request header
    
    Returns:
        dict: JWT payload if validation passes
        None: If valid
    
    Raises:
        AccessDenied: If token is Invalid or expired
    """
    # Get token from header
    auth_header = request.httprequest.headers.get('Authorization', '')
    
    if not auth_header.startswith('Bearer '):
        raise AccessDenied('Missing or invalid Authorization header. Expected: Bearer <token>')
    
    token = auth_header.split(' ')[1] if len(auth_header.split(' ')) > 1 else None
    
    if not token:
        raise AccessDenied('Token not provided')
    
    # Verify and decode JWT token
    try:
        secret = get_jwt_secret()
        payload = jwt.decode(token, secret, algorithms=[DEFAULT_JWT_ALGORITHM])
        
        # Save payload to request
        request.jwt_payload = payload
        request.jwt_user_id = payload.get('user_id')
        request.jwt_public_key = payload.get('public_key')
        
        return payload
        
    except jwt.ExpiredSignatureError:
        raise AccessDenied('Token has expired')
    except jwt.InvalidTokenError as e:
        _logger.warning(f'Invalid JWT token: {str(e)}')
        raise AccessDenied('Invalid token')
    except Exception as e:
        _logger.error(f'Error verifying JWT token: {str(e)}')
        raise AccessDenied('Error verifying token')


def get_jwt_user_id():
    """
    Get user_id from JWT token (if already verified)
    
    Returns:
        int: User ID or None
    """
    return getattr(request, 'jwt_user_id', None)


def get_jwt_public_key():
    """
    Get public_key from JWT token (if already verified)
    
    Returns:
        str: Public key or None
    """
    return getattr(request, 'jwt_public_key', None)
