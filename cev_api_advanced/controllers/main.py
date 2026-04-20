# -*- coding: utf-8 -*-
"""
Advanced REST Controller với Multi-authentication Support

Controller này hỗ trợ:
- JWT authentication
- API Key authentication
- OAuth authentication
- Rate limiting
- Audit logging
"""

import time
from functools import wraps

from odoo import http
from odoo.http import request
from odoo.addons.base_rest.controllers import main


def rate_limit_decorator(max_calls=100, period=60):
    """
    Decorator để rate limit API endpoints
    
    :param max_calls: Số lượng requests tối đa
    :param period: Thời gian (seconds)
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            user_id = request.env.user.id if request.env.user else None
            ip_address = request.httprequest.environ.get('REMOTE_ADDR')
            endpoint = request.httprequest.path
            
            # Check rate limit từ audit log
            audit_log = request.env['api.audit.log']
            allowed, reason = audit_log.check_rate_limit(user_id, ip_address, endpoint)
            
            if not allowed:
                return request.make_json_response({
                    'error': 'Rate limit exceeded',
                    'message': reason,
                    'code': 'RATE_LIMIT_EXCEEDED'
                }, status=429)
            
            return func(*args, **kwargs)
        return wrapper
    return decorator


def audit_log_decorator(func):
    """
    Decorator để log tất cả API calls
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        error_message = None
        error_traceback = None
        response_status = 200
        response_body = None
        
        try:
            result = func(*args, **kwargs)
            
            # Extract response status nếu là Response object
            if hasattr(result, 'status_code'):
                response_status = result.status_code
            elif isinstance(result, tuple) and len(result) == 2:
                response_status = result[1]
                result = result[0]
            
            response_body = str(result) if result else None
            return result
            
        except Exception as e:
            error_message = str(e)
            import traceback
            error_traceback = traceback.format_exc()
            response_status = 500
            raise
        finally:
            duration_ms = (time.time() - start_time) * 1000
            
            # Log request
            try:
                user_id = request.env.user.id if request.env.user else None
                auth_method = getattr(request, 'auth_method', 'unknown')
                ip_address = request.httprequest.environ.get('REMOTE_ADDR')
                user_agent = request.httprequest.environ.get('HTTP_USER_AGENT')
                endpoint = request.httprequest.path
                method = request.httprequest.method
                
                # Get request body
                request_body = None
                if hasattr(request, 'jsonrequest'):
                    import json
                    request_body = json.dumps(request.jsonrequest)
                
                # Get auth token ID nếu có
                auth_token_id = None
                if hasattr(request, 'jwt_payload'):
                    # Có thể lấy token ID từ JWT payload hoặc từ request
                    pass
                
                request.env['api.audit.log'].sudo().log_request(
                    endpoint=endpoint,
                    method=method,
                    user_id=user_id,
                    auth_method=auth_method,
                    ip_address=ip_address,
                    user_agent=user_agent,
                    request_body=request_body,
                    response_status=response_status,
                    response_body=response_body,
                    error_message=error_message,
                    error_traceback=error_traceback,
                    duration_ms=duration_ms,
                    auth_token_id=auth_token_id,
                )
            except Exception:
                # Không fail nếu log bị lỗi
                pass
    
    return wrapper


class CevApiAdvancedController(main.RestController):
    """
    Advanced REST Controller với multi-authentication support
    
    Hỗ trợ nhiều phương thức authentication:
    - JWT: Authorization: Bearer <jwt_token>
    - API Key: X-API-Key: <api_key>
    - OAuth: Authorization: Bearer <oauth_token>
    """
    _root_path = "/api/v2/"
    _collection_name = "cev.api.advanced.services"
    # Có thể dùng nhiều auth methods: "jwt_api_keycloak" hoặc "api_key" hoặc "public_or_jwt_api_keycloak"
    _default_auth = "public_or_jwt_api_keycloak"
    _default_cors = "*"
    _component_context_provider = "auth_jwt_component_context_provider"

