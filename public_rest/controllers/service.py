from odoo.addons.base_rest import restapi
from odoo.addons.base_rest.components.service import skip_secure_response, skip_secure_params, BaseRestService
from odoo.addons.base_rest_pydantic.restapi import PydanticModel
from odoo.addons.component.core import Component
from .schemas import  InputParam, OutputData, OutputItem
from extendable_pydantic import ExtendableModelMeta
from pydantic import BaseModel

class ProxyAPI_Param(BaseModel, metaclass=ExtendableModelMeta):
    data: dict = {}

class MrpService(Component):
    _inherit_id = 'base.rest.service'
    _name = 'mrp.api.service'
    _usage = 'demand'
    _collection = 'mrp.api.services'

    def _log_call_in_db_values(self, _request, *args, params=None, **kw):
        result = kw.get("result", False)
        if result:
            kw.update({"result": result.json()})
        return super(MrpService, self)._log_call_in_db_values(_request, *args, params, **kw)

    def _header(self):
        return {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer %s' % '21378isidiw7342183213', #TODO
        }

    @skip_secure_params
    @skip_secure_response
    @restapi.method(
        [(["/get"], ["POST"])],
        input_param=PydanticModel(InputParam),
        auth="public",
        type="json"
    )
    def import_session(self, body):
        try:
            data = body.dict()
            products = data.get('products', [])

            output = OutputData(items=[])
            for product_id in products:

                stock_forecast = self.env['report.stock.quantity'].read_group([
                    ("state", "=", "forecast"),
                    ("warehouse_id", "=", data.get('warehouse')),
                    ("product_id", "=", product_id),
                    ("date", ">=", data.get('startdate')),
                    ("date", "<=", data.get('enddate'))
                ],
                    ["__count", "product_qty:sum"],
                    ["date:day", "product_id"]
                )
                total_demand = 0
                for inventory in stock_forecast:
                    inventory_qty = total_demand + inventory['product_qty']
                    if inventory_qty >= 0:
                        continue

                    inventory_date = inventory['__range']['date:day']['from']
                    demand_qty = abs(inventory_qty)
                    item = OutputItem(
                        product_id=product_id,
                        demand_date= inventory_date,
                        demand_qty= demand_qty,
                    )
                    total_demand += demand_qty
                    output.append(item)
            return output
        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }
