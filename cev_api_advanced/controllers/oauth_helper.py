# -*- coding: utf-8 -*-
"""
OAuth Helper Controller

Controller này cung cấp helper endpoint để tạo OAuth URL đúng cách với state parameter.
"""

import json
import werkzeug.urls
import werkzeug.exceptions

from odoo import http
from odoo.http import request


class OAuthHelperController(http.Controller):
    """
    Helper controller để tạo OAuth URLs đúng cách
    """
    
    @http.route('/api/v2/auth/oauth/authorize', type='http', auth='none', methods=['GET'], csrf=False, cors='*')
    def oauth_authorize(self, provider_id=None, redirect_uri=None, db=None):
        """
        Helper endpoint để tạo OAuth authorization URL đúng cách
        
        Parameters:
        - provider_id: ID của OAuth provider (hoặc tên)
        - redirect_uri: URL để redirect sau khi authorize
        - db: Database name (optional, sẽ dùng từ session nếu không có)
        
        Usage:
        GET /api/v2/auth/oauth/authorize?provider_id=1&redirect_uri=http://localhost/callback&db=your_db
        
        Hoặc sử dụng provider name:
        GET /api/v2/auth/oauth/authorize?provider_name=Odoo%20API&redirect_uri=http://localhost/callback&db=your_db
        """
        from odoo.http import db_filter
        from odoo.addons.web.controllers.utils import ensure_db
        from odoo import SUPERUSER_ID
        
        # Lấy database name
        dbname = db or request.params.get('db') or request.session.db or request.db
        if not dbname:
            # Thử lấy từ URL hoặc config
            dbname = request.httprequest.host.split('.')[0] if '.' in request.httprequest.host else None
        
        if not dbname or not db_filter([dbname]):
            return request.make_json_response({
                'error': 'Database not specified or invalid',
                'code': 'MISSING_DATABASE',
                'message': 'Please specify database name: ?db=your_database_name'
            }, status=400)
        
        # Ensure database - điều này sẽ set database trong session
        try:
            ensure_db(db=dbname)
        except werkzeug.exceptions.HTTPException:
            # ensure_db có thể redirect, nếu redirect thì để nó xử lý
            raise
        except Exception:
            pass
        
        # Đảm bảo request.env được khởi tạo với database đúng
        # Khi auth='none', request.env được khởi tạo với uid=None
        # Cần đảm bảo request.env.cr đã được mở với database đúng
        # Sử dụng request.env(user=SUPERUSER_ID) để đảm bảo có quyền truy cập
        try:
            # Kiểm tra xem request.env.cr đã được mở chưa
            if not request.env or not request.env.cr or request.env.cr.closed:
                # Nếu cursor chưa được mở, có thể cần đợi Odoo khởi tạo
                # Trong trường hợp này, thử truy cập vào env để trigger khởi tạo
                _ = request.env.cr
        except (AttributeError, Exception):
            pass
        
        # Sử dụng request.env với SUPERUSER_ID để đảm bảo có quyền truy cập
        try:
            env = request.env(user=SUPERUSER_ID)
        except Exception:
            # Nếu không thể, sử dụng request.env hiện tại với sudo()
            env = request.env
        
        # Tìm provider - sử dụng sudo() để đảm bảo có quyền truy cập
        provider = None
        if provider_id:
            try:
                provider = env['auth.oauth.provider'].sudo().browse(int(provider_id))
            except (ValueError, TypeError):
                pass
        
        if not provider or not provider.exists():
            # Thử tìm bằng name
            provider_name = request.params.get('provider_name')
            if provider_name:
                provider = env['auth.oauth.provider'].sudo().search([
                    ('name', '=', provider_name),
                    ('enabled', '=', True)
                ], limit=1)
        
        if not provider or not provider.exists():
            return request.make_json_response({
                'error': 'OAuth provider not found',
                'code': 'PROVIDER_NOT_FOUND'
            }, status=404)
        
        # Tạo state
        redirect = redirect_uri or request.params.get('redirect_uri') or 'web'
        if not redirect.startswith(('//', 'http://', 'https://')):
            redirect = '%s%s' % (request.httprequest.url_root, redirect[1:] if redirect[0] == '/' else redirect)
        
        state = {
            'd': dbname,
            'p': provider.id,
            'r': werkzeug.urls.url_quote_plus(redirect),
        }
        
        # Tạo authorization URL
        return_url = request.httprequest.url_root + 'auth_oauth/signin'
        params = dict(
            response_type='token',
            client_id=provider.client_id,
            redirect_uri=return_url,
            scope=provider.scope or 'openid profile email',
            state=json.dumps(state),
        )
        
        auth_url = "%s?%s" % (provider.auth_endpoint, werkzeug.urls.url_encode(params))
        
        # Redirect đến OAuth provider
        return request.redirect(auth_url)
    
    @http.route('/api/v2/auth/oauth/url', type='http', auth='public', methods=['GET'], csrf=False, cors='*')
    def get_oauth_url(self, provider_id=None, redirect_uri=None, db=None):
        """
        Trả về OAuth authorization URL (không redirect)
        
        Parameters:
        - provider_id: ID của OAuth provider
        - provider_name: Tên của OAuth provider
        - redirect_uri: URL để redirect sau khi authorize
        - db: Database name (optional)
        
        Response:
        {
            "auth_url": "http://...",
            "provider_id": 1,
            "provider_name": "Odoo API"
        }
        """
        from odoo.http import db_filter, ensure_db
        
        # Lấy database name
        dbname = db or request.params.get('db') or request.session.db or request.db
        if not dbname:
            return request.make_json_response({
                'error': 'Database not specified',
                'code': 'MISSING_DATABASE',
                'message': 'Please specify database name: ?db=your_database_name'
            }, status=400)
        
        if not db_filter([dbname]):
            return request.make_json_response({
                'error': 'Invalid database',
                'code': 'INVALID_DATABASE'
            }, status=400)
        
        # Ensure database
        try:
            ensure_db(db=dbname)
        except Exception:
            pass
        
        # Tìm provider
        provider = None
        if provider_id:
            try:
                provider = request.env['auth.oauth.provider'].sudo().browse(int(provider_id))
            except (ValueError, TypeError):
                pass
        
        if not provider or not provider.exists():
            provider_name = request.params.get('provider_name')
            if provider_name:
                provider = request.env['auth.oauth.provider'].sudo().search([
                    ('name', '=', provider_name),
                    ('enabled', '=', True)
                ], limit=1)
        
        if not provider or not provider.exists():
            return request.make_json_response({
                'error': 'OAuth provider not found',
                'code': 'PROVIDER_NOT_FOUND'
            }, status=404)
        
        # Tạo state
        redirect = redirect_uri or request.params.get('redirect_uri') or 'web'
        if not redirect.startswith(('//', 'http://', 'https://')):
            redirect = '%s%s' % (request.httprequest.url_root, redirect[1:] if redirect[0] == '/' else redirect)
        
        state = {
            'd': dbname,
            'p': provider.id,
            'r': werkzeug.urls.url_quote_plus(redirect),
        }
        
        # Tạo authorization URL
        return_url = request.httprequest.url_root + 'auth_oauth/signin'
        params = dict(
            response_type='token',
            client_id=provider.client_id,
            redirect_uri=return_url,
            scope=provider.scope or 'openid profile email',
            state=json.dumps(state),
        )
        
        auth_url = "%s?%s" % (provider.auth_endpoint, werkzeug.urls.url_encode(params))
        
        return request.make_json_response({
            'auth_url': auth_url,
            'provider_id': provider.id,
            'provider_name': provider.name,
            'client_id': provider.client_id,
        })

