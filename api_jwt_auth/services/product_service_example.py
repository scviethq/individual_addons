# -*- coding: utf-8 -*-
"""
Product Service Example - Ví dụ sử dụng JWT với base_rest

Đây là file ví dụ để tham khảo cách tích hợp JWT authentication với base_rest.
Bạn có thể copy và chỉnh sửa cho module của mình.
"""

from functools import wraps
from odoo.addons.base_rest import restapi
from odoo.addons.component.core import Component
from odoo.addons.api_jwt_auth.services.base_rest_jwt_helper import (
    verify_jwt_token,
    get_jwt_user_id,
    get_jwt_public_key
)
from odoo.exceptions import AccessDenied
import logging

_logger = logging.getLogger(__name__)


def jwt_required_base_rest(f):
    """
    Decorator JWT cho base_rest service methods
    
    Sử dụng:
        @restapi.method(...)
        @jwt_required_base_rest
        def your_method(self, **params):
            # JWT đã được verify
            pass
    """
    @wraps(f)
    def wrapper(self, *args, **kwargs):
        try:
            verify_jwt_token()
        except AccessDenied as e:
            # Trả về error response dạng dict với status code
            # base_rest sẽ tự động convert thành JSON response với status 401
            return {
                'error': 'Unauthorized',
                'message': str(e),
                'code': 'JWT_REQUIRED'
            }, 401
        return f(self, *args, **kwargs)
    return wrapper


class ProductServiceExample(Component):
    """
    Product Service Example với JWT Authentication
    
    Lưu ý:
    - _collection phải match với collection name trong controller
    - auth="none" vì tự verify JWT
    - Sử dụng @jwt_required_base_rest decorator
    """
    _inherit = "base.rest.service"
    _name = "product.service.example"
    _usage = "product"
    _collection = "your.collection.name"  # ⚠️ Thay đổi theo collection của bạn
    _description = """
        Product Service với JWT Authentication
        Sử dụng JWT token từ module api_jwt_auth
    """

    @restapi.method(
        [(["/search"], "GET")],
        # input_param=PydanticModel(ProductSearchParam),  # Uncomment nếu dùng Pydantic
        # output_param=PydanticModelList(ProductResponse),  # Uncomment nếu dùng Pydantic
        auth="none",  # ✅ BẮT BUỘC: Phải là "none" vì tự verify JWT
    )
    @jwt_required_base_rest  # ✅ Verify JWT token
    def search(self, **params):
        """
        Tìm kiếm products với JWT authentication
        
        Query params:
        - name: Tên product
        - id: ID product
        - external_code: Mã ngoài
        """
        # JWT đã được verify, có thể dùng:
        user_id = get_jwt_user_id()
        public_key = get_jwt_public_key()
        
        _logger.info(f"Search products by user {user_id} with API key {public_key}")
        
        # Parse params
        name = params.get('name')
        product_id = params.get('id')
        external_code = params.get('external_code')
        
        # Build domain
        domain = []
        if name:
            domain.append(("name", "ilike", name))
        if product_id:
            domain.append(("id", "=", product_id))
        if external_code:
            domain.append(("external_code", "=", external_code))
        
        # Search products
        products = self.env["product.product"].sudo().search(domain)
        
        # Format response
        res = []
        for p in products:
            res.append({
                'id': p.id,
                'name': p.name,
                'default_code': p.default_code,
                'list_price': p.list_price,
                'categ_id': p.categ_id.id if p.categ_id else None,
                'categ_name': p.categ_id.name if p.categ_id else None,
            })
        
        return res

    @restapi.method(
        [(["/<int:id>"], "GET")],
        auth="none",
    )
    @jwt_required_base_rest
    def get(self, _id):
        """
        Lấy thông tin chi tiết product
        """
        product = self.env["product.product"].sudo().browse(_id)
        
        if not product.exists():
            return {
                'error': 'Not Found',
                'message': f'Product with ID {_id} not found',
                'code': 'PRODUCT_NOT_FOUND'
            }, 404
        
        return {
            'id': product.id,
            'name': product.name,
            'default_code': product.default_code,
            'list_price': product.list_price,
            'description': product.description,
            'categ_id': product.categ_id.id if product.categ_id else None,
            'categ_name': product.categ_id.name if product.categ_id else None,
        }

    @restapi.method(
        [(["/create"], "POST")],
        auth="none",
    )
    @jwt_required_base_rest
    def create(self, **params):
        """
        Tạo product mới
        """
        # Validate required fields
        if not params.get('name'):
            return {
                'error': 'Bad Request',
                'message': 'Field "name" is required',
                'code': 'MISSING_NAME'
            }, 400
        
        # Create product
        try:
            product = self.env["product.product"].sudo().create({
                'name': params.get('name'),
                'default_code': params.get('default_code'),
                'list_price': params.get('list_price', 0.0),
                'categ_id': params.get('categ_id'),
            })
            
            return {
                'id': product.id,
                'name': product.name,
                'message': 'Product created successfully'
            }
        except Exception as e:
            _logger.error(f'Error creating product: {str(e)}')
            return {
                'error': 'Internal Server Error',
                'message': str(e),
                'code': 'CREATE_ERROR'
            }, 500
