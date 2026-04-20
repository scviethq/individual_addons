from odoo.addons.base_rest.controllers import main

class mrpApiController(main.RestController):
    _root_path = "/api/v1/"
    _collection_name = "mrp.api.services"
    _default_auth = "jwt"
    _default_cors = "*"