from odoo import api, models
# from odoo.models import AbstractModel

class PublisherWarrantyContract(models.AbstractModel):
    _name = "publisher_warranty.contract.remove"
    _inherit = "publisher_warranty.contract"
    _description = 'Publisher Warranty Contract Remove'

    @api.model
    def _get_sys_logs(self):
        """
        Utility method to send a publisher warranty get logs messages.
        """
        msg = self._get_message()
        arguments = {'arg0': str(msg), "action": "update"}
        return {'contracts': {}, 'enterprise_info': {'enterprise_code': False, 'expiration_date': '2026-06-08 10:33:19'}, 'messages': [str(msg)]}