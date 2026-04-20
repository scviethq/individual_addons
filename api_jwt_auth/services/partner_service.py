# -*- coding: utf-8 -*-
"""
Partner Service - Demo CRUD API với JWT Authentication

Service này cung cấp các API endpoints để CRUD với res.partner,
sử dụng JWT authentication từ module api_jwt_auth.
"""

from odoo import http
from odoo.http import request
from odoo.addons.api_jwt_auth.controllers.main import jwt_required
from odoo.exceptions import ValidationError, AccessError
import json
import logging

_logger = logging.getLogger(__name__)


class PartnerServiceController(http.Controller):
    """
    Controller cung cấp CRUD API cho res.partner với JWT authentication
    """

    @http.route('/api/v1/partners', type='http', auth='none', methods=['GET'], csrf=False, cors='*')
    @jwt_required
    def list_partners(self, **kwargs):
        """
        Lấy danh sách partners
        
        Query parameters:
        - limit: Số lượng records (mặc định 20, tối đa 100)
        - offset: Số lượng records bỏ qua (mặc định 0)
        - search: Từ khóa tìm kiếm (tìm trong name, email)
        - domain: Domain filter dạng JSON (ví dụ: [["is_company", "=", true]])
        
        Response:
        {
            "data": [...],
            "count": 100,
            "limit": 20,
            "offset": 0
        }
        """
        try:
            # Lấy query parameters
            limit = int(kwargs.get('limit', 20))
            offset = int(kwargs.get('offset', 0))
            search = kwargs.get('search', '')
            domain_str = kwargs.get('domain', '[]')
            
            # Giới hạn limit tối đa
            if limit > 100:
                limit = 100
            if limit < 1:
                limit = 20
            
            # Parse domain nếu có
            domain = []
            try:
                if domain_str:
                    domain = json.loads(domain_str)
            except json.JSONDecodeError:
                return request.make_json_response({
                    'error': 'Bad Request',
                    'message': 'Invalid domain format. Expected JSON array.',
                    'code': 'INVALID_DOMAIN'
                }, status=400)
            
            # Thêm search domain nếu có
            if search:
                domain.append(['|', ('name', 'ilike', search), ('email', 'ilike', search)])
            
            # Lấy user_id từ JWT để filter partners của user (nếu cần)
            user_id = request.jwt_user_id
            
            # Query partners
            partners = request.env['res.partner'].sudo().search(domain, limit=limit, offset=offset, order='id desc')
            total_count = request.env['res.partner'].sudo().search_count(domain)
            
            # Format response
            data = []
            for partner in partners:
                data.append({
                    'id': partner.id,
                    'name': partner.name,
                    'email': partner.email,
                    'phone': partner.phone,
                    'mobile': partner.mobile,
                    'is_company': partner.is_company,
                    'street': partner.street,
                    'street2': partner.street2,
                    'city': partner.city,
                    'state_id': partner.state_id.id if partner.state_id else None,
                    'state_name': partner.state_id.name if partner.state_id else None,
                    'country_id': partner.country_id.id if partner.country_id else None,
                    'country_name': partner.country_id.name if partner.country_id else None,
                    'zip': partner.zip,
                    'vat': partner.vat,
                    'website': partner.website,
                })
            
            return request.make_json_response({
                'data': data,
                'count': total_count,
                'limit': limit,
                'offset': offset,
            }, status=200)
            
        except Exception as e:
            _logger.error(f'Error in list_partners: {str(e)}', exc_info=True)
            return request.make_json_response({
                'error': 'Internal Server Error',
                'message': 'An error occurred while fetching partners',
                'code': 'INTERNAL_ERROR'
            }, status=500)

    @http.route('/api/v1/partners/<int:partner_id>', type='http', auth='none', methods=['GET'], csrf=False, cors='*')
    @jwt_required
    def get_partner(self, partner_id, **kwargs):
        """
        Lấy thông tin chi tiết một partner
        
        Response:
        {
            "id": 1,
            "name": "...",
            ...
        }
        """
        try:
            partner = request.env['res.partner'].sudo().browse(partner_id)
            
            if not partner.exists():
                return request.make_json_response({
                    'error': 'Not Found',
                    'message': f'Partner with ID {partner_id} not found',
                    'code': 'PARTNER_NOT_FOUND'
                }, status=404)
            
            data = {
                'id': partner.id,
                'name': partner.name,
                'email': partner.email,
                'phone': partner.phone,
                'mobile': partner.mobile,
                'is_company': partner.is_company,
                'street': partner.street,
                'street2': partner.street2,
                'city': partner.city,
                'state_id': partner.state_id.id if partner.state_id else None,
                'state_name': partner.state_id.name if partner.state_id else None,
                'country_id': partner.country_id.id if partner.country_id else None,
                'country_name': partner.country_id.name if partner.country_id else None,
                'zip': partner.zip,
                'vat': partner.vat,
                'website': partner.website,
                'comment': partner.comment,
                'category_ids': [cat.id for cat in partner.category_id],
                'category_names': [cat.name for cat in partner.category_id],
            }
            
            return request.make_json_response(data, status=200)
            
        except Exception as e:
            _logger.error(f'Error in get_partner: {str(e)}', exc_info=True)
            return request.make_json_response({
                'error': 'Internal Server Error',
                'message': 'An error occurred while fetching partner',
                'code': 'INTERNAL_ERROR'
            }, status=500)

    @http.route('/api/v1/partners', type='http', auth='none', methods=['POST'], csrf=False, cors='*')
    @jwt_required
    def create_partner(self, **kwargs):
        """
        Tạo partner mới
        
        Request body (JSON):
        {
            "name": "Partner Name",
            "email": "email@example.com",
            "phone": "123456789",
            "is_company": false,
            ...
        }
        
        Response:
        {
            "id": 123,
            "name": "...",
            ...
        }
        """
        try:
            # Lấy JSON body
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
            
            # Validate required fields
            if not data.get('name'):
                return request.make_json_response({
                    'error': 'Bad Request',
                    'message': 'Field "name" is required',
                    'code': 'MISSING_NAME'
                }, status=400)
            
            # Lấy user_id từ JWT
            user_id = request.jwt_user_id
            
            # Prepare values
            values = {
                'name': data.get('name'),
                'email': data.get('email'),
                'phone': data.get('phone'),
                'mobile': data.get('mobile'),
                'is_company': data.get('is_company', False),
                'street': data.get('street'),
                'street2': data.get('street2'),
                'city': data.get('city'),
                'zip': data.get('zip'),
                'vat': data.get('vat'),
                'website': data.get('website'),
                'comment': data.get('comment'),
            }
            
            # Set state và country nếu có
            if data.get('state_id'):
                values['state_id'] = data.get('state_id')
            if data.get('country_id'):
                values['country_id'] = data.get('country_id')
            
            # Set categories nếu có
            if data.get('category_ids'):
                values['category_id'] = [(6, 0, data.get('category_ids'))]
            
            # Tạo partner
            try:
                partner = request.env['res.partner'].sudo().create(values)
            except ValidationError as e:
                return request.make_json_response({
                    'error': 'Validation Error',
                    'message': str(e),
                    'code': 'VALIDATION_ERROR'
                }, status=400)
            
            # Return created partner
            return request.make_json_response({
                'id': partner.id,
                'name': partner.name,
                'email': partner.email,
                'phone': partner.phone,
                'mobile': partner.mobile,
                'is_company': partner.is_company,
                'message': 'Partner created successfully'
            }, status=201)
            
        except Exception as e:
            _logger.error(f'Error in create_partner: {str(e)}', exc_info=True)
            return request.make_json_response({
                'error': 'Internal Server Error',
                'message': 'An error occurred while creating partner',
                'code': 'INTERNAL_ERROR'
            }, status=500)

    @http.route('/api/v1/partners/<int:partner_id>', type='http', auth='none', methods=['PUT'], csrf=False, cors='*')
    @jwt_required
    def update_partner(self, partner_id, **kwargs):
        """
        Cập nhật partner
        
        Request body (JSON):
        {
            "name": "Updated Name",
            "email": "newemail@example.com",
            ...
        }
        
        Response:
        {
            "id": 123,
            "name": "...",
            "message": "Partner updated successfully"
        }
        """
        try:
            # Kiểm tra partner tồn tại
            partner = request.env['res.partner'].sudo().browse(partner_id)
            
            if not partner.exists():
                return request.make_json_response({
                    'error': 'Not Found',
                    'message': f'Partner with ID {partner_id} not found',
                    'code': 'PARTNER_NOT_FOUND'
                }, status=404)
            
            # Lấy JSON body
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
            
            # Prepare values (chỉ update các field được gửi lên)
            values = {}
            allowed_fields = [
                'name', 'email', 'phone', 'mobile', 'is_company',
                'street', 'street2', 'city', 'zip', 'vat', 'website', 'comment',
                'state_id', 'country_id', 'category_ids'
            ]
            
            for field in allowed_fields:
                if field in data:
                    if field == 'category_ids':
                        values['category_id'] = [(6, 0, data[field])]
                    else:
                        values[field] = data[field]
            
            # Update partner
            try:
                partner.write(values)
            except ValidationError as e:
                return request.make_json_response({
                    'error': 'Validation Error',
                    'message': str(e),
                    'code': 'VALIDATION_ERROR'
                }, status=400)
            
            # Return updated partner
            return request.make_json_response({
                'id': partner.id,
                'name': partner.name,
                'email': partner.email,
                'phone': partner.phone,
                'mobile': partner.mobile,
                'is_company': partner.is_company,
                'message': 'Partner updated successfully'
            }, status=200)
            
        except Exception as e:
            _logger.error(f'Error in update_partner: {str(e)}', exc_info=True)
            return request.make_json_response({
                'error': 'Internal Server Error',
                'message': 'An error occurred while updating partner',
                'code': 'INTERNAL_ERROR'
            }, status=500)

    @http.route('/api/v1/partners/<int:partner_id>', type='http', auth='none', methods=['DELETE'], csrf=False, cors='*')
    @jwt_required
    def delete_partner(self, partner_id, **kwargs):
        """
        Xóa partner
        
        Response:
        {
            "message": "Partner deleted successfully"
        }
        """
        try:
            # Kiểm tra partner tồn tại
            partner = request.env['res.partner'].sudo().browse(partner_id)
            
            if not partner.exists():
                return request.make_json_response({
                    'error': 'Not Found',
                    'message': f'Partner with ID {partner_id} not found',
                    'code': 'PARTNER_NOT_FOUND'
                }, status=404)
            
            # Xóa partner
            try:
                partner.unlink()
            except Exception as e:
                return request.make_json_response({
                    'error': 'Delete Error',
                    'message': f'Cannot delete partner: {str(e)}',
                    'code': 'DELETE_ERROR'
                }, status=400)
            
            return request.make_json_response({
                'message': 'Partner deleted successfully',
                'id': partner_id
            }, status=200)
            
        except Exception as e:
            _logger.error(f'Error in delete_partner: {str(e)}', exc_info=True)
            return request.make_json_response({
                'error': 'Internal Server Error',
                'message': 'An error occurred while deleting partner',
                'code': 'INTERNAL_ERROR'
            }, status=500)
