# -*- coding: utf-8 -*-
"""
Product Pydantic Service - Full CRUD API với Pydantic v2

Service này cung cấp đầy đủ các operations:
- CREATE: Tạo mới product
- READ: Lấy thông tin product (get, search)
- UPDATE: Cập nhật product
- DELETE: Xóa product

Tất cả đều sử dụng Pydantic v2 cho validation và serialization.
"""

from odoo.addons.base_rest import restapi
from odoo.addons.base_rest_pydantic.restapi import PydanticModel, PydanticModelList
from odoo.addons.component.core import Component
from odoo.exceptions import ValidationError, AccessError
from werkzeug.exceptions import NotFound

from odoo.addons.cev_api_advanced.controllers.main import rate_limit_decorator, audit_log_decorator
from odoo.addons.cev_api_advanced.pydantic_models.product_models import (
    ProductCreate,
    ProductUpdate,
    ProductInfo,
    ProductShortInfo,
    ProductSearchParam,
    ProductSearchResponse,
    ProductDeleteResponse,
)


class ProductPydanticService(Component):
    """
    Product Pydantic REST Service
    
    Service này sử dụng Pydantic v2 để:
    - Validate input/output
    - Generate OpenAPI schema
    - Type-safe serialization/deserialization
    """
    _inherit = "base.rest.service"
    _name = "product.pydantic.service"
    _usage = "product_pydantic"
    _collection = "cev.api.advanced.services"
    _description = """
        Product Pydantic Services
        Full CRUD API với Pydantic v2 validation
        Hỗ trợ JWT và API Key authentication
    """

    # ========== CREATE ==========
    
    @restapi.method(
        [(["/", "/create"], "POST")],
        input_param=PydanticModel(ProductCreate),
        output_param=PydanticModel(ProductInfo),
        auth="public_or_jwt_api_keycloak",
    )
    @rate_limit_decorator(max_calls=50, period=60)
    @audit_log_decorator
    def create(self, product_create: ProductCreate):
        """
        Tạo mới product
        
        :param product_create: ProductCreate model chứa thông tin product
        :return: ProductInfo model với thông tin product vừa tạo
        """
        # Validate categ_id nếu có
        if product_create.categ_id:
            category = self.env['product.category'].browse(product_create.categ_id)
            if not category.exists():
                raise ValidationError(f"Product category with ID {product_create.categ_id} not found")
        
        # Validate uom_id nếu có
        if product_create.uom_id:
            uom = self.env['uom.uom'].browse(product_create.uom_id)
            if not uom.exists():
                raise ValidationError(f"UOM with ID {product_create.uom_id} not found")
        
        # Validate uom_po_id nếu có
        if product_create.uom_po_id:
            uom_po = self.env['uom.uom'].browse(product_create.uom_po_id)
            if not uom_po.exists():
                raise ValidationError(f"Purchase UOM with ID {product_create.uom_po_id} not found")
        
        # Prepare values để create
        values = product_create.model_dump(exclude_none=True)
        
        # Convert Decimal to float cho Odoo
        if 'list_price' in values and values['list_price'] is not None:
            values['list_price'] = float(values['list_price'])
        if 'standard_price' in values and values['standard_price'] is not None:
            values['standard_price'] = float(values['standard_price'])
        if 'weight' in values and values['weight'] is not None:
            values['weight'] = float(values['weight'])
        if 'volume' in values and values['volume'] is not None:
            values['volume'] = float(values['volume'])
        
        # Tạo product
        product = self.env['product.product'].create(values)
        
        # Convert sang ProductInfo
        return ProductInfo.from_orm(product)
    
    # ========== READ ==========
    
    @restapi.method(
        [(["/<int:id>", "/<int:id>/get"], "GET")],
        output_param=PydanticModel(ProductInfo),
        auth="public_or_jwt_api_keycloak",
    )
    @audit_log_decorator
    def get(self, _id: int):
        """
        Lấy thông tin product theo ID
        
        :param _id: Product ID
        :return: ProductInfo model với thông tin product
        """
        product = self.env['product.product'].browse(_id)
        
        if not product.exists():
            raise NotFound(f"Product with ID {_id} not found")
        
        # Convert sang ProductInfo
        return ProductInfo.from_orm(product)
    
    @restapi.method(
        [(["/search"], "GET")],
        input_param=PydanticModel(ProductSearchParam),
        output_param=PydanticModel(ProductSearchResponse),
        auth="public_or_jwt_api_keycloak",
    )
    @rate_limit_decorator(max_calls=100, period=60)
    @audit_log_decorator
    def search(self, search_param: ProductSearchParam):
        """
        Tìm kiếm products với filters và pagination
        
        :param search_param: ProductSearchParam model chứa search criteria
        :return: ProductSearchResponse model với danh sách products
        """
        # Build domain
        domain = []
        
        if search_param.name:
            domain.append(('name', 'ilike', search_param.name))
        
        if search_param.default_code:
            domain.append(('default_code', '=', search_param.default_code))
        
        if search_param.barcode:
            domain.append(('barcode', '=', search_param.barcode))
        
        if search_param.type:
            domain.append(('type', '=', search_param.type))
        
        if search_param.categ_id:
            domain.append(('categ_id', '=', search_param.categ_id))
        
        if search_param.sale_ok is not None:
            domain.append(('sale_ok', '=', search_param.sale_ok))
        
        if search_param.purchase_ok is not None:
            domain.append(('purchase_ok', '=', search_param.purchase_ok))
        
        if search_param.active is not None:
            domain.append(('active', '=', search_param.active))
        
        # Search với pagination
        products = self.env['product.product'].search(
            domain,
            limit=search_param.limit,
            offset=search_param.offset,
            order='name asc'
        )
        
        # Count total
        total = self.env['product.product'].search_count(domain)
        
        # Convert sang ProductShortInfo
        rows = [ProductShortInfo.from_orm(p) for p in products]
        
        return ProductSearchResponse(
            count=total,
            limit=search_param.limit,
            offset=search_param.offset,
            rows=rows
        )
    
    # ========== UPDATE ==========
    
    @restapi.method(
        [(["/<int:id>/update"], "PUT")],
        input_param=PydanticModel(ProductUpdate),
        output_param=PydanticModel(ProductInfo),
        auth="public_or_jwt_api_keycloak",
    )
    @rate_limit_decorator(max_calls=50, period=60)
    @audit_log_decorator
    def update(self, _id: int, product_update: ProductUpdate):
        """
        Cập nhật thông tin product
        
        :param _id: Product ID
        :param product_update: ProductUpdate model chứa thông tin cần cập nhật
        :return: ProductInfo model với thông tin product đã cập nhật
        """
        product = self.env['product.product'].browse(_id)
        
        if not product.exists():
            raise NotFound(f"Product with ID {_id} not found")
        
        # Validate categ_id nếu có
        if product_update.categ_id is not None:
            category = self.env['product.category'].browse(product_update.categ_id)
            if not category.exists():
                raise ValidationError(f"Product category with ID {product_update.categ_id} not found")
        
        # Validate uom_id nếu có
        if product_update.uom_id is not None:
            uom = self.env['uom.uom'].browse(product_update.uom_id)
            if not uom.exists():
                raise ValidationError(f"UOM with ID {product_update.uom_id} not found")
        
        # Validate uom_po_id nếu có
        if product_update.uom_po_id is not None:
            uom_po = self.env['uom.uom'].browse(product_update.uom_po_id)
            if not uom_po.exists():
                raise ValidationError(f"Purchase UOM with ID {product_update.uom_po_id} not found")
        
        # Prepare values để update (chỉ lấy các field không None)
        values = product_update.model_dump(exclude_none=True)
        
        # Convert Decimal to float cho Odoo
        if 'list_price' in values and values['list_price'] is not None:
            values['list_price'] = float(values['list_price'])
        if 'standard_price' in values and values['standard_price'] is not None:
            values['standard_price'] = float(values['standard_price'])
        if 'weight' in values and values['weight'] is not None:
            values['weight'] = float(values['weight'])
        if 'volume' in values and values['volume'] is not None:
            values['volume'] = float(values['volume'])
        
        # Update product
        product.write(values)
        
        # Convert sang ProductInfo
        return ProductInfo.from_orm(product)
    
    # ========== DELETE ==========
    
    @restapi.method(
        [(["/<int:id>/delete"], "DELETE")],
        output_param=PydanticModel(ProductDeleteResponse),
        auth="public_or_jwt_api_keycloak",
    )
    @rate_limit_decorator(max_calls=20, period=60)
    @audit_log_decorator
    def delete(self, _id: int):
        """
        Xóa product
        
        :param _id: Product ID
        :return: ProductDeleteResponse model với kết quả
        """
        product = self.env['product.product'].browse(_id)
        
        if not product.exists():
            raise NotFound(f"Product with ID {_id} not found")
        
        # Check quyền xóa
        try:
            product.check_access_rights('unlink', raise_exception=True)
            product.check_access_rule('unlink')
        except AccessError:
            raise AccessError("You don't have permission to delete this product")
        
        # Lưu ID trước khi xóa
        deleted_id = product.id
        
        # Xóa product
        product.unlink()
        
        return ProductDeleteResponse(
            success=True,
            message=f"Product with ID {deleted_id} deleted successfully",
            deleted_id=deleted_id
        )
    
    # ========== BATCH OPERATIONS ==========
    
    @restapi.method(
        [(["/batch/create"], "POST")],
        input_param=PydanticModelList(ProductCreate, min_items=1, max_items=100),
        output_param=PydanticModelList(ProductInfo),
        auth="public_or_jwt_api_keycloak",
    )
    @rate_limit_decorator(max_calls=10, period=60)
    @audit_log_decorator
    def batch_create(self, products: list[ProductCreate]):
        """
        Tạo nhiều products cùng lúc (batch create)
        
        :param products: List of ProductCreate models
        :return: List of ProductInfo models
        """
        results = []
        
        for product_create in products:
            # Validate categ_id nếu có
            if product_create.categ_id:
                category = self.env['product.category'].browse(product_create.categ_id)
                if not category.exists():
                    raise ValidationError(f"Product category with ID {product_create.categ_id} not found")
            
            # Validate uom_id nếu có
            if product_create.uom_id:
                uom = self.env['uom.uom'].browse(product_create.uom_id)
                if not uom.exists():
                    raise ValidationError(f"UOM with ID {product_create.uom_id} not found")
            
            # Validate uom_po_id nếu có
            if product_create.uom_po_id:
                uom_po = self.env['uom.uom'].browse(product_create.uom_po_id)
                if not uom_po.exists():
                    raise ValidationError(f"Purchase UOM with ID {product_create.uom_po_id} not found")
            
            # Prepare values
            values = product_create.model_dump(exclude_none=True)
            
            # Convert Decimal to float
            if 'list_price' in values and values['list_price'] is not None:
                values['list_price'] = float(values['list_price'])
            if 'standard_price' in values and values['standard_price'] is not None:
                values['standard_price'] = float(values['standard_price'])
            if 'weight' in values and values['weight'] is not None:
                values['weight'] = float(values['weight'])
            if 'volume' in values and values['volume'] is not None:
                values['volume'] = float(values['volume'])
            
            # Create product
            product = self.env['product.product'].create(values)
            results.append(ProductInfo.from_orm(product))
        
        return results


