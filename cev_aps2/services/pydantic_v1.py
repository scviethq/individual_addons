
from odoo.addons.base_rest import restapi
from odoo.addons.base_rest_pydantic.restapi import PydanticModel, PydanticModelList
from odoo.addons.component.core import Component

from .pydantic_models import ResourceInfo, ResourceSearchParam


class APSApiV1Service(Component):
    _inherit = "base.rest.service"
    _name = "aps.pydantic.service"
    _usage = "v1"
    _collection = "cev.aps.services"
    _description = """
        APS API Services v1
        Services developed with the new api provided by base_rest and pydantic
    """

    @restapi.method(
        [(["/resources/<int:id>"], "GET")],
        output_param=PydanticModel(ResourceInfo),
        auth="public",
    )
    def get_resource(self, _id):
        resource =  self.env["resource.resource"].sudo().browse(_id)
        return ResourceInfo.from_orm(resource)

    @restapi.method(
        [(["/resources"], "GET")],
        input_param=PydanticModel(ResourceSearchParam),
        output_param=PydanticModelList(ResourceInfo),
        auth="public",
    )
    def search_resources(self, search_param):
        domain = []
        if search_param.type:
            domain.append(("resource_type", "=", search_param.type))
        if search_param.name:
            domain.append(("name", "like", search_param.name))
        if search_param.id:
            domain.append(("id", "=", search_param.id))
        res = []
        for r in self.env["resource.resource"].sudo().search(domain):
            res.append(ResourceInfo.from_orm(r))
        return res
