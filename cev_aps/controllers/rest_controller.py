from odoo.addons.base_rest.controllers import main

class apsApiController(main.RestController):
    _root_path = "/api/aps/v1/"
    _collection_name = "api.aps.services"
    _default_auth = "jwt"
    _default_cors = "*"