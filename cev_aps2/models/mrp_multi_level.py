from odoo import models, fields, api, _
import logging
import requests
from datetime import timedelta
_logger = logging.getLogger(__name__)


class MultiLevelMrp(models.TransientModel):
    _inherit = "mrp.multi.level"

    @api.model
    def _init_mrp_move_from_stock_move(self, product_mrp_area):
        external_url = self.env["ir.config_parameter"].sudo().get_param("cev_aps2.mrp_external_inventory")
        if not external_url:
            return super(MultiLevelMrp, self)._init_mrp_move_from_stock_move(product_mrp_area)

        action = self.env.ref('cev_aps2.action_server_init_mrp_from_external_stock_move').with_context(
            active_model=product_mrp_area._name,
            active_ids=product_mrp_area.ids,
            active_id=product_mrp_area.id,
        )
        try:
            action.run()
            return True
        except Exception as e:
            _logger.warning(
                'MRP init from external stock move: scenario <%s> encountered server action issue %s',
                product_mrp_area.id, str(e),
                exc_info=True)
            return True

    @api.model
    def _get_external_inventory(self, product_id, location_id):
        external_url = self.env["ir.config_parameter"].sudo().get_param("cev_aps2.mrp_external_inventory")
        response = requests.post(external_url, json={
            'product_id': product_id,
            'location_id': location_id
        })
        if response.status_code != 200:
            _logger.error("Request failed (%s): %s", response.status_code, response.text)
            return []

        try:
            move_vals = response.json()
        except ValueError:
            _logger.error("Response is not valid JSON: %s", response.text)
            move_vals = []
        return move_vals

    @api.model
    def _init_mrp_move_grouped_demand(self, product_mrp_area):
        last_date = None
        last_qty = 0.00
        onhand = (
            0.0
            if product_mrp_area.supply_method == "phantom"
            else product_mrp_area.qty_available
        )
        grouping_delta = product_mrp_area.mrp_nbr_days
        demand_origin = []

        if (
            product_mrp_area.mrp_move_ids
            and onhand < product_mrp_area.mrp_minimum_stock
        ):
            last_date = self._get_safety_stock_target_date(product_mrp_area)
            demand_origin.append("Safety Stock")
            move = fields.first(product_mrp_area.mrp_move_ids)
            if last_date and (
                fields.Date.from_string(move.mrp_date)
                >= last_date + timedelta(days=grouping_delta)
            ):
                name = _("Safety Stock")
                origin = ",".join(list({x for x in demand_origin if x}))
                qtytoorder = self._get_qty_to_order(
                    product_mrp_area, last_date, 0, onhand
                )
                cm = self.create_action(
                    product_mrp_area_id=product_mrp_area,
                    mrp_date=last_date,
                    mrp_qty=qtytoorder,
                    name=name,
                    values=dict(origin=origin, mrp_move=move),
                )
                qty_ordered = cm.get("qty_ordered", 0.0)
                onhand = onhand + qty_ordered
                last_date = None
                last_qty = 0.00
                demand_origin = []

        for move in product_mrp_area.mrp_move_ids:
            if self._exclude_move(move):
                continue
            if (
                last_date
                and (
                    fields.Date.from_string(move.mrp_date)
                    >= last_date + timedelta(days=grouping_delta)
                )
                and (
                    (onhand + last_qty + move.mrp_qty)
                    < product_mrp_area.mrp_minimum_stock
                    or (onhand + last_qty) < product_mrp_area.mrp_minimum_stock
                )
            ):
                name = _(
                    "Grouped Demand of %(product_name)s for %(delta_days)d Days"
                ) % dict(
                    product_name=product_mrp_area.product_id.display_name,
                    delta_days=grouping_delta,
                )
                origin = ",".join(list({x for x in demand_origin if x}))
                qtytoorder = self._get_qty_to_order(
                    product_mrp_area, last_date, last_qty, onhand
                )
                cm = self.create_action(
                    product_mrp_area_id=product_mrp_area,
                    mrp_date=last_date,
                    mrp_qty=qtytoorder,
                    name=name,
                    values=dict(origin=origin, mrp_move=move),
                )
                qty_ordered = cm.get("qty_ordered", 0.0)
                onhand = onhand + last_qty + qty_ordered
                last_date = None
                last_qty = 0.00
                demand_origin = []
            if (
                onhand + last_qty + move.mrp_qty
            ) < product_mrp_area.mrp_minimum_stock or (
                onhand + last_qty
            ) < product_mrp_area.mrp_minimum_stock:
                if not last_date:
                    last_date = fields.Date.from_string(move.mrp_date)
                    last_qty = move.mrp_qty
                else:
                    last_qty += move.mrp_qty
            else:
                last_date = fields.Date.from_string(move.mrp_date)
                onhand += move.mrp_qty
            if move.mrp_type == "d":
                demand_origin.append(move.origin or move.name)

        if last_date and last_qty != 0.00:
            name = _(
                "Grouped Demand of %(product_name)s for %(delta_days)d Days"
            ) % dict(
                product_name=product_mrp_area.product_id.display_name,
                delta_days=grouping_delta,
            )
            origin = ",".join(list({x for x in demand_origin if x}))
            qtytoorder = self._get_qty_to_order(
                product_mrp_area, last_date, last_qty, onhand
            )
            cm = self.create_action(
                product_mrp_area_id=product_mrp_area,
                mrp_date=last_date,
                mrp_qty=qtytoorder,
                name=name,
                values=dict(origin=origin, mrp_move=move),
            )
            qty_ordered = cm.get("qty_ordered", 0.0)
            onhand += qty_ordered
            last_qty -= qty_ordered

        if (onhand + last_qty) < product_mrp_area.mrp_minimum_stock:
            mrp_date = self._get_safety_stock_target_date(product_mrp_area)
            qtytoorder = self._get_qty_to_order(product_mrp_area, mrp_date, 0, onhand)
            name = _("Safety Stock")
            cm = self.create_action(
                product_mrp_area_id=product_mrp_area,
                mrp_date=mrp_date,
                mrp_qty=qtytoorder,
                name=name,
                values=dict(origin=name, mrp_move=move),
            )
            qty_ordered = cm["qty_ordered"]
            onhand += qty_ordered

    @api.model
    def _init_mrp_move_non_grouped_demand(self, product_mrp_area):
        onhand = (
            0.0
            if product_mrp_area.supply_method == "phantom"
            else product_mrp_area.qty_available
        )
        for move in product_mrp_area.mrp_move_ids:
            if self._exclude_move(move):
                continue
            # This works because mrp moves are ordered by:
            # product_mrp_area_id, mrp_date, mrp_type desc, id
            if onhand + move.mrp_qty < product_mrp_area.mrp_minimum_stock:
                qtytoorder = self._get_qty_to_order(
                    product_mrp_area,
                    self._get_safety_stock_target_date(product_mrp_area),
                    0,
                    onhand,
                )
                name = _("Safety Stock")
                cm = self.create_action(
                    product_mrp_area_id=product_mrp_area,
                    mrp_date=self._get_safety_stock_target_date(product_mrp_area),
                    mrp_qty=qtytoorder,
                    name=name,
                    values=dict(origin=name, mrp_move=move),
                )
                qty_ordered = cm["qty_ordered"]
                onhand += qty_ordered

            qtytoorder = self._get_qty_to_order(
                product_mrp_area, move.mrp_date, move.mrp_qty, onhand
            )
            if qtytoorder > 0.0:
                cm = self.create_action(
                    product_mrp_area_id=product_mrp_area,
                    mrp_date=move.mrp_date,
                    mrp_qty=qtytoorder,
                    name=move.name or "",
                    values=dict(origin=move.origin or "", mrp_move=move),
                )
                qty_ordered = cm["qty_ordered"]
                onhand += move.mrp_qty + qty_ordered
            else:
                onhand += move.mrp_qty
        if onhand < product_mrp_area.mrp_minimum_stock:
            mrp_date = self._get_safety_stock_target_date(product_mrp_area)
            qtytoorder = self._get_qty_to_order(product_mrp_area, mrp_date, 0, onhand)
            name = _("Safety Stock")
            cm = self.create_action(
                product_mrp_area_id=product_mrp_area,
                mrp_date=mrp_date,
                mrp_qty=qtytoorder,
                name=name,
                values=dict(origin=name, mrp_move=move),
            )
            qty_ordered = cm["qty_ordered"]
            onhand += qty_ordered

    @api.model
    def _prepare_planned_order_data(
            self, product_mrp_area, qty, mrp_date_supply, mrp_action_date, name, values
    ):
        res = super(MultiLevelMrp, self)._prepare_planned_order_data(product_mrp_area, qty, mrp_date_supply, mrp_action_date, name, values)
        move_ids = values.get('mrp_move')
        if move_ids:
            res.update({
                "mrp_move_ids": [(4, move.id) for move in move_ids]
            })
        return res