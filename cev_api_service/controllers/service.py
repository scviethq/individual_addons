from odoo.addons.base_rest import restapi
from odoo.addons.api_jwt_auth.controllers.main import jwt_required
from odoo.addons.api_jwt_auth.services.base_rest_jwt_helper import verify_jwt_token
from odoo.addons.base_rest.components.service import skip_secure_response, skip_secure_params
from odoo.addons.base_rest_pydantic.restapi import PydanticModel, PydanticModelList
from odoo.addons.component.core import Component
from datetime import date,datetime

from odoo.exceptions import AccessDenied
from .schemas import ProductBase,  ProductResponse, ProductSearchParam, BomComponent, BomCreate, \
    BomResponse, WorkcenterBase, WorkcenterResponse, DemandToStockCreate, StockDemandScenario

from extendable_pydantic import ExtendableModelMeta
from pydantic import BaseModel
DATE_FORMAT = '%Y-%m-%d'

class ProxyAPI_Param(BaseModel, metaclass=ExtendableModelMeta):
    data: dict = {}

class MrpProductService(Component):
    _inherit = "base.rest.service"
    _name = "mrp.product.services"
    _usage = "product"
    _collection = "api.mrp.services"
    _description = """Product API"""

    def _get(self, _id):
        return self.env["product.product"].browse(_id)

    def _model(self):
        return self.env["product.product"].sudo()

    @skip_secure_params
    @skip_secure_response
    @restapi.method(
        [(["/create"], ["POST"])],
        auth="public",
        input_param=PydanticModel(ProductBase),
        output_param=PydanticModelList(ProductResponse),
        type="json",
        csrf=False
    )
    def create_product(self, **params):
        try:
            product_input = params.get("data") or params
            uom_vals = product_input.get('uom') or {}
            uom = self.env['uom.uom'].sudo().search([('external_code', '=', uom_vals.get('external_code'))])
            if not uom:
                factor = uom_vals.get("factor", 0)
                match uom_vals.get("factor", 0):
                    case 1:
                        uom_type = 'reference'
                    case _ if factor > 1:
                        uom_type = 'smaller'
                    case _:
                        uom_type = 'bigger'
                uom = self.env['uom.uom'].sudo().create({
                    'name': uom_vals.get('name'),
                    'external_code': uom_vals.get('external_code'),
                    'factor': uom_vals.get('factor'),
                    'uom_type': uom_type,
                    'category_id': uom_vals.get('category')
                })
            # vals = product_input.model_dump(exclude_unset=True)
            vals = {
                'name': product_input.get('name'),
                'default_code': product_input.get('default_code'),
                'external_code': product_input.get('external_code'),
                'uom_id': uom.id
            }
            product = self._model().create(vals)
            return ProductResponse.model_validate(product).model_dump(exclude_unset=True)
        except Exception as e:
            raise ValueError(str(e))

    @restapi.method(
        [(["/<int:id>/get", "/<int:id>"], "GET")],
        output_param=PydanticModel(ProductResponse),
        auth="public",
    )
    def get(self, _id):
        product = self._get(_id).sudo()
        return ProductResponse.model_validate(product)

    @skip_secure_params
    @skip_secure_response
    @restapi.method(
        [(["/search"], "GET")],
        input_param=PydanticModel(ProductSearchParam),
        output_param=PydanticModelList(ProductResponse),
        auth="none",
    )
    def search(self, **params):
        try:
            verify_jwt_token()
        except AccessDenied as e:
            return {
                'error': 'Unauthorized',
                'message': str(e),
                'code': 'JWT_REQUIRED'
            }, 401

        # Lấy user_id từ JWT (nếu cần)
        # user_id = self.jwt_user_id
        productParam = ProductSearchParam.model_validate(params)
        domain = []
        if productParam.name:
            domain.append(("name", "like", productParam.name))
        if productParam.id:
            domain.append(("id", "=", productParam.id))
        if productParam.external_code:
            domain.append(("external_code", "=", productParam.external_code))
        res = []
        for p in self.env["product.product"].sudo().search(domain):
            res.append(ProductResponse.model_validate(p).model_dump())
        return res


class MrpBomService(Component):
    _inherit = "base.rest.service"
    _name = "mrp.bom.services"
    _usage = "bom"
    _collection = "api.mrp.services"
    _description = "API BOM"

    def _model(self):
        return self.env['mrp.bom'].sudo()

    def _get_uom(self, uom_name):
        uom = self.env['uom.uom'].sudo().search([('name', 'like', uom_name)], limit=1)
        return uom.id or None

    def _get_woc(self, woc_name):
        woc = self.env['mrp.workcenter'].sudo().search([('name', 'like', woc_name)], limit=1)
        return woc.id or None

    @skip_secure_params
    @skip_secure_response
    @restapi.method(
        [(["/create"], ["POST"])],
        auth="public",
        input_param=PydanticModel(BomCreate),
        output_param=PydanticModel(BomResponse),
        type="json",
        csrf=False
    )
    def create_bom(self, **params):
        try:
            bom_input = params.get("data") or params
            product_template = bom_input.get('product') and self.env['product.product'].browse(int(bom_input.get('product'))) or False
            vals = {
                'product_id': int(bom_input.get('product')),
                'product_tmpl_id': product_template.id,
                'product_qty': bom_input.get('quantity'),
                'external_code': bom_input.get('external_code'),
                'bom_line_ids': [(0, 0, {
                    'product_id': component.get('product'),
                    'product_qty': component.get('quantity', 1),
                    'product_uom_id': self._get_uom(component.get('uom')) or 1
                }) for component in bom_input.get('components', [])],
                'operation_ids': [(0, 0, {
                    'name': op.get('name'),
                    'sequence': op.get('sequence', 1),
                    'workcenter_id': self._get_uom(op.get('workcenter')) or 1,
                    'time_cycle_manual': op.get('duration')
                }) for op in bom_input.get('operations', [])]
            }
            bom = self._model().create(vals)
            # return BomResponse.model_validate(bom).model_dump(exclude_unset=True)
            return {"id": bom.id}
        except Exception as e:
            raise ValueError(str(e))


class MrpWorkcenterService(Component):
    _inherit = "base.rest.service"
    _name = "mrp.workcenter.services"
    _usage = "workcenter"
    _collection = "api.mrp.services"
    _description = "API Workcenter"

    def _model(self):
        return self.env['mrp.workcenter'].sudo()

    @skip_secure_params
    @skip_secure_response
    @restapi.method(
        [(["/create"], ["POST"])],
        auth="public",
        input_param=PydanticModel(WorkcenterBase),
        output_param=PydanticModel(WorkcenterResponse),
        type="json",
        csrf=False
    )
    def create_workcenter(self, **params):
        try:
            workcenter_input = params.get("data") or params
            capacity_vals = workcenter_input.get('capacity_ids') or []
            capacity_ids = [(0, 0, {
                'product_id': capacity.get('product_id'),
                'product_uom_id': capacity.get('product_uom_id'),
                'capacity': capacity.get('capacity'),
                'time_start': capacity.get('setup_time'),
                'time_stop': capacity.get('cleanup_time')
            }) for capacity in capacity_vals]
            vals = {
                'name': workcenter_input.get('name'),
                'external_code': workcenter_input.get('external_code'),
                'code': workcenter_input.get('external_code'),
                'default_capacity': workcenter_input.get('default_capacity'),
                'costs_hour': workcenter_input.get('costs_hour'),
                'time_start': workcenter_input.get('setup_time'),
                'time_stop': workcenter_input.get('cleanup_time'),
                'capacity_ids': capacity_ids
            }
            workcenter = self._model().create(vals)
            return {"id": workcenter.id}
        except Exception as e:
            raise ValueError(str(e))

class MrpDemandToStockService(Component):
    _inherit = "base.rest.service"
    _name = "mrp.demand.to.stock.services"
    _usage = "demand_to_stock"
    _collection = "api.mrp.services"
    _description = "API Demand to Stock"

    def _model(self):
        return self.env['mrp.stock.demand'].sudo()

    @skip_secure_params
    @skip_secure_response
    @restapi.method(
        [(["/create"], ["POST"])],
        auth="public",
        input_param=PydanticModel(DemandToStockCreate),
        # output_param=PydanticModel(DemandToStockResponse),
        type="json",
        csrf=False
    )
    def create(self, **params):
        try:
            demand_to_stock_input = params.get("data") or params
            vals = {
                'mrp_area_id': demand_to_stock_input.get('scenario'),
                'product_id': demand_to_stock_input.get('product'),
                'fullfill_qty': demand_to_stock_input.get('quantity'),
                'demand_date': demand_to_stock_input.get('date')
            }
            demand_to_stock = self._model().create(vals)
            return {"id": demand_to_stock.id}
        except Exception as e:
            raise ValueError(str(e))
    
    @skip_secure_params
    @skip_secure_response
    @restapi.method(
        [(["/scenario_create"], ["POST"])],
        auth="public",
        input_param=PydanticModel(StockDemandScenario),
        # output_param=PydanticModel(DemandToStockResponse),
        type="json",
        csrf=False
    )
    def scenario_create(self, **params):
        try:
            input_data = params.get("data") or params
            demands = input_data.get('demands') or []
            demands_vals = []
            for demand in demands:
                demands_vals.append((0, 0, {
                    'product_id': demand.get('product'),
                    'fullfill_qty': demand.get('quantity'),
                    'demand_date': demand.get('date')
                }))
            scenario = self.env['mrp.area'].browse(input_data.get('id'))
            if not scenario:
                raise ValueError("Scenario not found")
            scenario.demand_ids = demands_vals
            return {"id": scenario.id}
        except Exception as e:
            raise ValueError(str(e))