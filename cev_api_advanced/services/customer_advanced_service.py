# -*- coding: utf-8 -*-
"""
Customer Advanced Service với Rate Limiting và Audit Logging

Service này minh họa cách sử dụng các tính năng nâng cao:
- Rate limiting
- Audit logging
- Multi-authentication support
"""

from odoo.addons.base_rest import restapi
from odoo.addons.component.core import Component
from odoo.addons.cev_api_advanced.controllers import main
rate_limit_decorator = main.rate_limit_decorator
audit_log_decorator = main.audit_log_decorator


class CustomerAdvancedService(Component):
    """
    Customer Advanced REST Service
    
    Service này sử dụng các decorators để:
    - Rate limiting
    - Audit logging
    - Multi-authentication (JWT hoặc API Key)
    """
    _inherit = "base.rest.service"
    _name = "customer.advanced.service"
    _usage = "customer"
    _collection = "cev.api.advanced.services"
    _description = """
        Customer Advanced Services
        Cung cấp các API để quản lý customer với tính năng nâng cao
        Hỗ trợ JWT và API Key authentication
    """

    @restapi.method(
        [(["/search"], "GET")],
        auth="public_or_jwt_api_keycloak",  # Hỗ trợ cả JWT và API Key
    )
    @rate_limit_decorator(max_calls=100, period=60)
    @audit_log_decorator
    def search(self, name=None, limit=20, offset=0):
        """
        Tìm kiếm customer với rate limiting và audit logging
        
        :param name: Tên customer để tìm kiếm (optional)
        :param limit: Số lượng kết quả tối đa (default: 20)
        :param offset: Số lượng bản ghi bỏ qua (default: 0)
        :return: Dictionary chứa count và rows
        """
        domain = []
        if name:
            domain.append(("name", "ilike", name))
        
        partners = self.env["res.partner"].search(domain, limit=limit, offset=offset)
        total = self.env["res.partner"].search_count(domain)
        
        rows = []
        for partner in partners:
            rows.append(self._to_json(partner))
        
        return {
            "count": total,
            "rows": rows,
        }

    @restapi.method(
        [(["/", "/create"], "POST")],
        auth="public_or_jwt_api_keycloak",
    )
    @rate_limit_decorator(max_calls=50, period=60)
    @audit_log_decorator
    def create(self, **params):
        """
        Tạo mới customer với rate limiting và audit logging
        
        :param params: Dictionary chứa thông tin customer
        :return: Dictionary chứa thông tin customer vừa tạo
        """
        if not params.get("name"):
            return {
                "error": "Tên customer là bắt buộc",
                "code": "MISSING_NAME"
            }, 400
        
        partner = self.env["res.partner"].create(self._prepare_params(params))
        return self._to_json(partner)

    @restapi.method(
        [(["/<int:id>", "/<int:id>/get"], "GET")],
        auth="public_or_jwt_api_keycloak",
    )
    @audit_log_decorator
    def get(self, _id):
        """
        Lấy thông tin customer theo ID
        
        :param _id: ID của customer
        :return: Dictionary chứa thông tin customer
        """
        partner = self.env["res.partner"].browse(_id)
        if not partner.exists():
            return {
                "error": "Customer không tồn tại",
                "code": "NOT_FOUND"
            }, 404
        
        return self._to_json(partner)

    @restapi.method(
        [(["/<int:id>/update"], "PUT")],
        auth="public_or_jwt_api_keycloak",
    )
    @rate_limit_decorator(max_calls=50, period=60)
    @audit_log_decorator
    def update(self, _id, **params):
        """
        Cập nhật thông tin customer
        
        :param _id: ID của customer
        :param params: Dictionary chứa thông tin cần cập nhật
        :return: Dictionary chứa thông tin customer đã cập nhật
        """
        partner = self.env["res.partner"].browse(_id)
        if not partner.exists():
            return {
                "error": "Customer không tồn tại",
                "code": "NOT_FOUND"
            }, 404
        
        partner.write(self._prepare_params(params))
        return self._to_json(partner)

    # ========== Private methods ==========
    
    def _prepare_params(self, params):
        """Chuẩn bị parameters trước khi create/update"""
        prepared = params.copy()
        
        if "country" in prepared:
            country = prepared.pop("country")
            if isinstance(country, dict) and country.get("id"):
                prepared["country_id"] = country["id"]
            elif isinstance(country, int):
                prepared["country_id"] = country
        
        if "state" in prepared:
            state = prepared.pop("state")
            if isinstance(state, dict) and state.get("id"):
                prepared["state_id"] = state["id"]
            elif isinstance(state, int):
                prepared["state_id"] = state
        
        return prepared

    def _to_json(self, partner):
        """Chuyển đổi partner record thành dictionary JSON"""
        return {
            "id": partner.id,
            "name": partner.name,
            "email": partner.email or "",
            "phone": partner.phone or "",
            "mobile": partner.mobile or "",
            "street": partner.street or "",
            "street2": partner.street2 or "",
            "city": partner.city or "",
            "zip": partner.zip or "",
            "country": {
                "id": partner.country_id.id if partner.country_id else None,
                "name": partner.country_id.name if partner.country_id else "",
            } if partner.country_id else None,
            "state": {
                "id": partner.state_id.id if partner.state_id else None,
                "name": partner.state_id.name if partner.state_id else "",
            } if partner.state_id else None,
            "is_company": partner.is_company,
        }

