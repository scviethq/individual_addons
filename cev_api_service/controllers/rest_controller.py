from odoo.addons.base_rest.controllers import main

class mrpApiController(main.RestController):
    _root_path = "/api/mrp/v1/"
    _collection_name = "api.mrp.services"
    _default_auth = "public"
    _default_cors = "*"