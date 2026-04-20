# -*- coding: utf-8 -*-
"""
Customer Pydantic Service - Full CRUD API với Pydantic v2

Service này cung cấp đầy đủ các operations:
- CREATE: Tạo mới customer
- READ: Lấy thông tin customer (get, search)
- UPDATE: Cập nhật customer
- DELETE: Xóa customer

Tất cả đều sử dụng Pydantic v2 cho validation và serialization.
"""

from odoo.addons.base_rest import restapi
from odoo.addons.base_rest_pydantic.restapi import PydanticModel, PydanticModelList
from odoo.addons.component.core import Component
from odoo.exceptions import ValidationError, AccessError
from werkzeug.exceptions import NotFound

from odoo.addons.cev_api_advanced.controllers.main import rate_limit_decorator, audit_log_decorator
from odoo.addons.cev_api_advanced.pydantic_models.customer_models import (
    CustomerCreate,
    CustomerUpdate,
    CustomerInfo,
    CustomerShortInfo,
    CustomerSearchParam,
    CustomerSearchResponse,
    CustomerDeleteResponse,
)


class CustomerPydanticService(Component):
    """
    Customer Pydantic REST Service
    
    Service này sử dụng Pydantic v2 để:
    - Validate input/output
    - Generate OpenAPI schema
    - Type-safe serialization/deserialization
    """
    _inherit = "base.rest.service"
    _name = "customer.pydantic.service"
    _usage = "customer_pydantic"
    _collection = "cev.api.advanced.services"
    _description = """
        Customer Pydantic Services
        Full CRUD API với Pydantic v2 validation
        Hỗ trợ JWT và API Key authentication
    """

    # ========== CREATE ==========
    
    @restapi.method(
        [(["/", "/create"], "POST")],
        input_param=PydanticModel(CustomerCreate),
        output_param=PydanticModel(CustomerInfo),
        auth="public_or_jwt_api_keycloak",
    )
    @rate_limit_decorator(max_calls=50, period=60)
    @audit_log_decorator
    def create(self, customer_create: CustomerCreate):
        """
        Tạo mới customer
        
        :param customer_create: CustomerCreate model chứa thông tin customer
        :return: CustomerInfo model với thông tin customer vừa tạo
        """
        # Validate country_id nếu có
        if customer_create.country_id:
            country = self.env['res.country'].browse(customer_create.country_id)
            if not country.exists():
                raise ValidationError(f"Country with ID {customer_create.country_id} not found")
        
        # Validate state_id nếu có
        if customer_create.state_id:
            state = self.env['res.country.state'].browse(customer_create.state_id)
            if not state.exists():
                raise ValidationError(f"State with ID {customer_create.state_id} not found")
        
        # Prepare values để create
        values = customer_create.model_dump(exclude_none=True)
        
        # Tạo customer
        partner = self.env['res.partner'].create(values)
        
        # Convert sang CustomerInfo
        return CustomerInfo.from_orm(partner)
    
    # ========== READ ==========
    
    @restapi.method(
        [(["/<int:id>", "/<int:id>/get"], "GET")],
        output_param=PydanticModel(CustomerInfo),
        auth="public_or_jwt_api_keycloak",
    )
    @audit_log_decorator
    def get(self, _id: int):
        """
        Lấy thông tin customer theo ID
        
        :param _id: Customer ID
        :return: CustomerInfo model với thông tin customer
        """
        partner = self.env['res.partner'].browse(_id)
        
        if not partner.exists():
            raise NotFound(f"Customer with ID {_id} not found")
        
        # Convert sang CustomerInfo
        return CustomerInfo.from_orm(partner)
    
    @restapi.method(
        [(["/search"], "GET")],
        input_param=PydanticModel(CustomerSearchParam),
        output_param=PydanticModel(CustomerSearchResponse),
        auth="public_or_jwt_api_keycloak",
    )
    @rate_limit_decorator(max_calls=100, period=60)
    @audit_log_decorator
    def search(self, search_param: CustomerSearchParam):
        """
        Tìm kiếm customers với filters và pagination
        
        :param search_param: CustomerSearchParam model chứa search criteria
        :return: CustomerSearchResponse model với danh sách customers
        """
        # Build domain
        domain = []
        
        if search_param.name:
            domain.append(('name', 'ilike', search_param.name))
        
        if search_param.email:
            domain.append(('email', '=', search_param.email))
        
        if search_param.phone:
            domain.append('|')
            domain.append(('phone', '=', search_param.phone))
            domain.append(('mobile', '=', search_param.phone))
        
        if search_param.city:
            domain.append(('city', 'ilike', search_param.city))
        
        if search_param.country_id:
            domain.append(('country_id', '=', search_param.country_id))
        
        if search_param.state_id:
            domain.append(('state_id', '=', search_param.state_id))
        
        if search_param.is_company is not None:
            domain.append(('is_company', '=', search_param.is_company))
        
        # Search với pagination
        partners = self.env['res.partner'].search(
            domain,
            limit=search_param.limit,
            offset=search_param.offset,
            order='name asc'
        )
        
        # Count total
        total = self.env['res.partner'].search_count(domain)
        
        # Convert sang CustomerShortInfo
        rows = [CustomerShortInfo.from_orm(p) for p in partners]
        
        return CustomerSearchResponse(
            count=total,
            limit=search_param.limit,
            offset=search_param.offset,
            rows=rows
        )
    
    # ========== UPDATE ==========
    
    @restapi.method(
        [(["/<int:id>/update"], "PUT")],
        input_param=PydanticModel(CustomerUpdate),
        output_param=PydanticModel(CustomerInfo),
        auth="public_or_jwt_api_keycloak",
    )
    @rate_limit_decorator(max_calls=50, period=60)
    @audit_log_decorator
    def update(self, _id: int, customer_update: CustomerUpdate):
        """
        Cập nhật thông tin customer
        
        :param _id: Customer ID
        :param customer_update: CustomerUpdate model chứa thông tin cần cập nhật
        :return: CustomerInfo model với thông tin customer đã cập nhật
        """
        partner = self.env['res.partner'].browse(_id)
        
        if not partner.exists():
            raise NotFound(f"Customer with ID {_id} not found")
        
        # Validate country_id nếu có
        if customer_update.country_id is not None:
            country = self.env['res.country'].browse(customer_update.country_id)
            if not country.exists():
                raise ValidationError(f"Country with ID {customer_update.country_id} not found")
        
        # Validate state_id nếu có
        if customer_update.state_id is not None:
            state = self.env['res.country.state'].browse(customer_update.state_id)
            if not state.exists():
                raise ValidationError(f"State with ID {customer_update.state_id} not found")
        
        # Prepare values để update (chỉ lấy các field không None)
        values = customer_update.model_dump(exclude_none=True)
        
        # Update customer
        partner.write(values)
        
        # Convert sang CustomerInfo
        return CustomerInfo.from_orm(partner)
    
    # ========== DELETE ==========
    
    @restapi.method(
        [(["/<int:id>/delete"], "DELETE")],
        output_param=PydanticModel(CustomerDeleteResponse),
        auth="public_or_jwt_api_keycloak",
    )
    @rate_limit_decorator(max_calls=20, period=60)
    @audit_log_decorator
    def delete(self, _id: int):
        """
        Xóa customer
        
        :param _id: Customer ID
        :return: CustomerDeleteResponse model với kết quả
        """
        partner = self.env['res.partner'].browse(_id)
        
        if not partner.exists():
            raise NotFound(f"Customer with ID {_id} not found")
        
        # Check quyền xóa
        try:
            partner.check_access_rights('unlink', raise_exception=True)
            partner.check_access_rule('unlink')
        except AccessError:
            raise AccessError("You don't have permission to delete this customer")
        
        # Lưu ID trước khi xóa
        deleted_id = partner.id
        
        # Xóa customer
        partner.unlink()
        
        return CustomerDeleteResponse(
            success=True,
            message=f"Customer with ID {deleted_id} deleted successfully",
            deleted_id=deleted_id
        )
    
    # ========== BATCH OPERATIONS ==========
    
    @restapi.method(
        [(["/batch/create"], "POST")],
        input_param=PydanticModelList(CustomerCreate, min_items=1, max_items=100),
        output_param=PydanticModelList(CustomerInfo),
        auth="public_or_jwt_api_keycloak",
    )
    @rate_limit_decorator(max_calls=10, period=60)
    @audit_log_decorator
    def batch_create(self, customers: list[CustomerCreate]):
        """
        Tạo nhiều customers cùng lúc (batch create)
        
        :param customers: List of CustomerCreate models
        :return: List of CustomerInfo models
        """
        results = []
        
        for customer_create in customers:
            # Validate country_id nếu có
            if customer_create.country_id:
                country = self.env['res.country'].browse(customer_create.country_id)
                if not country.exists():
                    raise ValidationError(f"Country with ID {customer_create.country_id} not found")
            
            # Validate state_id nếu có
            if customer_create.state_id:
                state = self.env['res.country.state'].browse(customer_create.state_id)
                if not state.exists():
                    raise ValidationError(f"State with ID {customer_create.state_id} not found")
            
            # Prepare values
            values = customer_create.model_dump(exclude_none=True)
            
            # Create customer
            partner = self.env['res.partner'].create(values)
            results.append(CustomerInfo.model_validate(partner))
        
        return results
    
    @restapi.method(
        [(["/batch/update"], "PUT")],
        input_param=PydanticModelList(CustomerUpdate, min_items=1, max_items=100),
        output_param=PydanticModelList(CustomerInfo),
        auth="public_or_jwt_api_keycloak",
    )
    @rate_limit_decorator(max_calls=10, period=60)
    @audit_log_decorator
    def batch_update(self, customers: list[CustomerUpdate]):
        """
        Cập nhật nhiều customers cùng lúc (batch update)
        
        ⚠️ LƯU Ý: Method này yêu cầu mỗi CustomerUpdate phải có field `id` 
        (cần thêm vào model nếu muốn dùng)
        
        :param customers: List of CustomerUpdate models
        :return: List of CustomerInfo models
        """
        # Note: Cần thêm id vào CustomerUpdate model để implement batch update
        # Hoặc sử dụng format khác như: {id: {...values}}
        raise NotImplementedError("Batch update requires ID in update model. Use individual update instead.")

