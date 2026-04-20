from odoo.addons.base_rest import restapi
from odoo.addons.base_rest.components.service import skip_secure_response, skip_secure_params
from odoo.addons.base_rest_pydantic.restapi import PydanticModel
from odoo.addons.component.core import Component
from datetime import date,datetime

from .schemas import SessionImportSchema, InputParam, OutputItem, OutputData
from extendable_pydantic import ExtendableModelMeta
import json
from pydantic import BaseModel
DATE_FORMAT = '%Y-%m-%d'

class ProxyAPI_Param(BaseModel, metaclass=ExtendableModelMeta):
    data: dict = {}

class CevApsScheduleService(Component):
    _inherit_id = 'base.rest.service'
    _name = 'cev.aps.service'
    _usage = 'schedule'
    _collection = 'api.aps.services'

    def _log_call_in_db_values(self, _request, *args, params=None, **kw):
        result = kw.get("result", False)
        if result:
            kw.update({"result": result.json()})
        return super(CevApsScheduleService, self)._log_call_in_db_values(_request, *args, params, **kw)

    def _header(self):
        return {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer %s' % '21378isidiw7342183213', #TODO
        }

    @skip_secure_params
    @skip_secure_response
    @restapi.method(
        [(["/import"], ["POST"])],
        input_param=PydanticModel(SessionImportSchema),
        auth="public",
        type="json"
    )
    def import_session(self, body):
        try:
            data = body.dict()
            # 1. Tạo session mới
            session = self.env['cev.aps.scheduling.session'].create({
                'name': f"Session {data.get('start_time')}",
                'start_time': data.get('start_time'),
                'horizon': data.get('horizon'),
                'is_persistent': data.get('is_persistent', False),
            })
            # 2. Tạo resource
            resource_map = {}
            for code, res in data.get('resources', {}).items():
                vals = res.copy()
                vals['code'] = code
                resource = self.env['cev.aps.resource'].create(vals)
                resource_map[code] = resource.id
            # 3. Tạo job và task
            for job_code, job in data.get('jobs', {}).items():
                job_rec = self.env['cev.aps.job'].create({
                    'name': job.get('name'),
                    'code': job_code,
                    'session_id': session.id,
                })
                for idx, task in enumerate(job.get('tasks', [])):
                    self.env['cev.aps.task'].create({
                        'name': f"{job.get('name')} - {task.get('code')}",
                        'code': task.get('code'),
                        'skill_id': 1,  # Cần mapping task_type phù hợp
                        'session_id': session.id,
                        'job_id': job_rec.id,
                        'job_sequence': idx + 1,
                        'planned_duration': task.get('duration'),
                        'description': str(task.get('required_resources')),
                    })
            # 4. Tạo rule
            for rule in data.get('rules', []):
                self.env['cev.aps.rule'].create({
                    'session_id': session.id,
                    'type': rule.get('type'),
                    'apply_to': json.dumps(rule.get('applyTo')),
                    'constraints': rule.get('constraints'),
                    'value': rule.get('value'),
                })
            return {
                'status': 'success',
                'session_id': session.id,
                'message': 'Import thành công'
            }
        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }

class TestService(Component):
    _inherit = "base.rest.service"
    _name = "api.aps.services"
    _usage = "token"
    _collection = "api.aps.services"
    _description = """
        Miniapp API
    """

    @skip_secure_params
    @skip_secure_response
    @restapi.method(
        [(["/verify_token"], "POST")],
        auth="jwt",
    )
    def verify_token(self, **params):
        login_token = params.get('token')

        return {
            'success': True,
            'fullname': '',
            'email': '',
            'mobile': '',
            'cif': '',
            'ref_code': '',  # TODO
            'bank_account_ref': ''  # TODO
        }

    @skip_secure_params
    @skip_secure_response
    @restapi.method(
        [(["/get-demand"], ["POST"])],
        auth="public",
        type="json",
        csrf=False
    )
    def get_demand(self, **params):
        try:
            data = params
            products = data.get('products', [])

            output = OutputData(items=[])
            for product_id in products:

                stock_forecast = self.env['report.stock.quantity'].sudo().read_group([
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
                    output.items.append(item)
            return output.model_dump()
        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }

    @skip_secure_params
    @skip_secure_response
    @restapi.method(
        [(["/get-inventory"], ["POST"])],
        auth="public",
        type="json",
        csrf=False
    )
    def get_inventory(self, **params):
        try:
            product_id = params.get('product_id', False)
            location_id = params.get('location_id', False)
            location = self.env['stock.location'].browse(location_id).sudo()
            product = self.env['product.product'].browse(product_id).sudo()
            move_obj = self.env["stock.move"].sudo()
            # mrp_move_obj = self.env["mrp.move"]
            in_domain = self._in_stock_moves_domain(location, product)
            in_moves = move_obj.search(in_domain)
            out_domain = self._out_stock_moves_domain(location, product)
            out_moves = move_obj.search(out_domain)
            move_vals = []
            if in_moves:
                for move in in_moves:
                    move_data = self._prepare_mrp_move_data_from_stock_move(
                        move, direction="in"
                    )
                    if move_data:
                        move_vals.append(move_data)
            if out_moves:
                for move in out_moves:
                    move_data = self._prepare_mrp_move_data_from_stock_move(
                        move, direction="out"
                    )
                    if move_data:
                        move_vals.append(move_data)
            # mrp_move_obj.create(move_vals)
            return {'inventory': move_vals}
            # return {}

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }

    def _in_stock_moves_domain(self, locations, product):
        return [
            ("product_id", "=", product.id),
            ("state", "not in", ["done", "cancel"]),
            ("product_qty", ">", 0.00),
            "!",
            ("location_id", "child_of", locations.ids),
            "|",
            ("location_dest_id", "child_of", locations.ids),
            ("location_final_id", "child_of", locations.ids),
        ]

    def _out_stock_moves_domain(self, locations, product):
        return [
            ("product_id", "=", product.id),
            ("state", "not in", ["done", "cancel"]),
            ("product_qty", ">", 0.00),
            ("location_id", "child_of", locations.ids),
            "|",
            "!",
            ("location_dest_id", "child_of", locations.ids),
            "!",
            ("location_final_id", "child_of", locations.ids),
        ]

    def _prepare_mrp_move_data_from_stock_move(
        self, move, direction="in"
    ):
        # area = product_mrp_area.mrp_area_id
        if direction == "out":
            mrp_type = "d"
            product_qty = -move.product_qty
        else:
            mrp_type = "s"
            product_qty = move.product_qty
        po = po_line = None
        mo = origin = order_number = order_origin = parent_product_id = None
        if move.purchase_line_id:
            po = move.purchase_line_id.order_id
            order_number = po.name
            order_origin = po.origin
            origin = "po"
            po = move.purchase_line_id.order_id.id
            po_line = move.purchase_line_id.id
        elif move.production_id or move.raw_material_production_id:
            production = move.production_id or move.raw_material_production_id
            order_number = production.name
            order_origin = production.origin
            origin = "mo"
            mo = production.id
        elif move.move_dest_ids:
            for move_dest_id in move.move_dest_ids.filtered("production_id"):
                production = move_dest_id.production_id
                order_number = production.name
                order_origin = production.origin
                origin = "mo"
                mo = move_dest_id.production_id.id
                parent_product_id = (
                    move_dest_id.production_id.product_id or move_dest_id.product_id
                ).id
        if not order_number:
            source = (move.picking_id or move).origin
            order_number = source or (move.picking_id or move).name
            origin = "mv"
        # The date to display is based on the timezone of the warehouse.
        # today_tz = area._datetime_to_date_tz()
        today_tz = datetime.today()
        move_date_tz = move.date
        if move_date_tz > today_tz:
            mrp_date = move_date_tz
        else:
            mrp_date = today_tz
        return {
            "product_id": move.product_id.id,
            "product_mrp_area_id": None,
            "production_id": mo,
            "purchase_order_id": po,
            "purchase_line_id": po_line,
            "stock_move_id": move.id,
            "mrp_qty": product_qty,
            "current_qty": product_qty,
            "mrp_date": mrp_date.strftime(DATE_FORMAT),
            "current_date": move.date.strftime(DATE_FORMAT),
            "mrp_type": mrp_type,
            "mrp_origin": origin or "",
            "mrp_order_number": order_number,
            "parent_product_id": parent_product_id,
            "name": order_number,
            "origin": order_origin,
            "state": move.state,
        }
    
from ortools.sat.python import cp_model
# from .rule_handler import handle_rule
import math
import ast
from typing import Dict, List, Tuple, Callable

class ApsScheduler:
    def __init__(self, input_data):
        self.input_data = input_data
        self.model = cp_model.CpModel()

    def schedule(self, percent=100):
        if not self.input_data:
            return None
        central_resource_type = self.input_data.central_resource_type
        optimize = self.input_data.optimize
        constraints = self.input_data.constraints
        resources = central_resource_type and [r for r in self.input_data.resources if r.type == central_resource_type] or self.input_data.resources
        jobs = self.input_data.jobs
        # jobs = jobs[:int(len(jobs) * percent / 100)]
        labors = self.input_data.labors
        # rules = self.input_data.rules
        horizon = self.input_data.horizon
        # start_time = self.input_data.start_time

        resource_groups: Dict[str, List[str]] = {}
        resources_dict = {}
        for res_info in resources:
            res_id = res_info.id
            resources_dict[res_id] = res_info

        labor_dict = {}
        for labor in labors:
            labor_dict[labor.id] = labor

        # Lưu các interval cho từng resource
        resource_intervals = {res.id: [] for res in resources}
        resource_duration = {res.id: [] for res in resources}
        labor_intervals = {}
        all_tasks = []
        inverse_index_tasks = {}
        all_sub_tasks = []
        cost_terms = []
        resource_selection_vars = {}
        task_intervals = {}
        all_capacities = {}
        total_start = []
        interval_transfer_time = {}

        for job_info in jobs:
            previous_ends = None
            for task_id, task in enumerate(job_info.tasks):
                name = f"{job_info.id}_{task.code}"
                task.name = name
                item_code = job_info.item_code
                item_capacity_dict={}
                inverse_index_tasks[task.code] = task

                # Tìm tất cả resource phù hợp với loại yêu cầu
                available_resources = task.avail_resources
                # sub_available_resources = task.role_id.resource_ids.filtered(lambda r: r.resource_type != central_resource_type).ids
                if not available_resources:
                    raise ValueError(f"No available resources for type {task.resource_type}")

                # Tạo biến cho mỗi resource có thể
                task_intervals[name] = [] # Lưu các interval của task này
                quantity_vars = []  # Lưu biến số lượng sản phẩm trên mỗi máy
                main_duration_vars = []
                cost_info = []

                for res_id in available_resources:
                    res_info = resources_dict[res_id]
                    # Tạo biến cho số lượng sản phẩm trên∂ máy này
                    quantity_on_res = self.model.NewIntVar(0, job_info.quantity, f"quantity_{name}_{res_id}")
                    quantity_vars.append(quantity_on_res)
                    # Đảm bảo số lượng sản phẩm trên mỗi máy phải bằng yêu cầu của job
                    # hoặc bằng 0 (không sử dụng máy này)
                    request_quantity = job_info.quantity
                    # Tính thời gian xử lý dựa trên tốc độ của máy
                    setup_time = res_info.setup_time
                    cleanup_time = res_info.cleanup_time
                    processing_time = setup_time + cleanup_time + math.ceil(task.duration * request_quantity / res_info.capacity)
                    transfer_time = task.transfer_qty and setup_time + cleanup_time + math.ceil(task.duration * task.transfer_qty / res_info.capacity) or 0
                    # Tạo biến để kiểm tra xem task có được thực hiện trên máy này không
                    task_on_resource = self.model.NewBoolVar(f"task_on_{name}_{res_id}")

                    # Nếu quantity_on_res  = request_quatity thì task_on_resource = True, ngược lại task_on_resource = False
                    # self.model.Add(quantity_on_res == request_quantity).OnlyEnforceIf(task_on_resource)
                    # self.model.Add(quantity_on_res == 0).OnlyEnforceIf(task_on_resource.Not())

                    capacity_mapping = [cap for cap in res_info.items_capacities if cap.item_code == item_code]
                    if capacity_mapping:
                        capacity_mapping = capacity_mapping[0]
                        setup_time = capacity_mapping.setup_time
                        cleanup_time = capacity_mapping.cleanup_time
                        processing_time = setup_time + cleanup_time + math.ceil(task.duration * request_quantity/capacity_mapping.capacity)
                        transfer_time = task.transfer_qty and setup_time + cleanup_time + math.ceil(task.duration * task.transfer_qty/capacity_mapping.capacity) or 0
                    num_parts = math.ceil(processing_time / res_info.unit_range)
                    resource_durations = []
                    if name not in resource_selection_vars:
                        resource_selection_vars[name] = []
                    resource_selection_vars[name].append(task_on_resource)
                    # Sau khi thêm tất cả các biến cho task này, đảm bảo chỉ một máy được chọn
                    if res_id == available_resources[-1]:  # Nếu đây là máy cuối cùng trong danh sách
                        self.model.Add(sum(resource_selection_vars[name]) == 1)  # Chỉ một máy được chọn

                    for ip in range(num_parts):
                        part_duration = self.model.NewIntVar(0, 240, f"duration_{name}_{res_id}_{ip}")
                        resource_durations.append(part_duration)

                        # Nếu task không được cấp cho máy thì part_duration = 0, ngược lại part_duration = processing_time
                        main_duration_vars.append(part_duration)
                        resource_duration[res_id].append(part_duration)
                        cost_info.append({"cost": resources_dict[res_id].cost, "duration_var": part_duration})

                        # if task.locked_keys and "resource_id" in ast.literal_eval(task.locked_keys) and res_id == task.resource_id.id:
                        #     self.model.Add(task_on_resource == 1)

                        start = self.model.NewIntVar(0, horizon, f"start_{name}_{res_id}_{ip}")
                        end = self.model.NewIntVar(0, horizon, f"end_{name}_{res_id}_{ip}")
                        all_capacities[start.name] = capacity_mapping and capacity_mapping.capacity/task.duration or res_info.capacity/task.duration
                        # if task.locked_keys and "date_start" in ast.literal_eval(task.locked_keys) and task.start_time:
                        #     self.model.Add(start == task.start_time).OnlyEnforceIf(task_on_resource)

                        # Thêm interval cho resource
                        interval = self.model.NewIntervalVar(start, part_duration, end, f"int_{name}_{res_id}_{ip}")
                        resource_intervals[res_id].append(interval)
                        task_intervals[name].append(interval)
                        cost_terms.append(resources_dict[res_id].cost * part_duration)

                        if(ip == 0):
                            self.model.Add(part_duration >= min(res_info.unit_range, processing_time)).OnlyEnforceIf(task_on_resource)
                        self.model.Add(part_duration ==0 ).OnlyEnforceIf(task_on_resource.Not())
                        all_tasks.append((name, res_id, start, end, quantity_on_res, task_on_resource))
                    self.model.Add(sum(resource_durations) == int(processing_time) + (num_parts - 1) * (setup_time + cleanup_time)).OnlyEnforceIf(task_on_resource)
                    self.model.Add(sum(resource_durations) == 0).OnlyEnforceIf(task_on_resource.Not())

                # Cập nhật previous_end là thời gian kết thúc của task
                # if task_intervals[name]:
                #     previous_ends = task_intervals[name]

        # Ràng buộc không trùng lịch trên cùng resource
        for res_id, intervals in resource_intervals.items():
            self.model.AddNoOverlap(intervals)

        #Tính thời gian kết thúc trên từng máy
        machines_max_end = {}
        for res_id in resource_intervals:
            machine_end = self.model.NewIntVar(0, horizon, f"machine_end_{res_id}")
            self.model.AddMaxEquality(machine_end, [itv.EndExpr() for itv in resource_intervals[res_id]])
            machines_max_end[res_id] = machine_end
        
        #Ràng buộc không trùng lịch với cùng một labor
        for labor_id, l_intervals in labor_intervals.items():
            self.model.AddNoOverlap(l_intervals)

        # Ràng buộc lịch làm việc của resource
        overtimes = []
        for res_id, res_info in resources_dict.items():
            in_ranges = {}
            machine_ops = resource_intervals[res_id]  # Danh sách biến task trên resource
            for interval in machine_ops:
                ops_name = interval.name
                in_ranges[ops_name] = []
                for i, cal in enumerate(res_info.calendar):
                    start_time = cal.start_time
                    end_time = cal.end_time
                    in_range = self.model.NewBoolVar(f"calendar_{ops_name}_{i}")
                    self.model.Add(interval.StartExpr() >= start_time).OnlyEnforceIf(in_range)
                    self.model.Add(interval.StartExpr() < end_time).OnlyEnforceIf(in_range)
                    self.model.Add(interval.EndExpr() <= end_time).OnlyEnforceIf(in_range)
                    in_ranges[ops_name].append(in_range)
                if len(in_ranges[ops_name]) > 0:
                    self.model.Add(sum(in_ranges[ops_name]) == 1)

        # Ràng buộc thứ tự theo depend_on_ids
        for job_info in jobs:
            for task in job_info.tasks:
                depend_tasks = [inverse_index_tasks[t_code] for t_code in task.depend_on_ids]
                if not depend_tasks:
                    continue
                for task_interval in task_intervals.get(f"{task.name}", []):
                    for d_task in depend_tasks:
                        for d_interval in task_intervals.get(f"{d_task.name}", []):
                            if interval_transfer_time.get(d_interval.name, 0):
                                self.model.Add(task_interval.StartExpr() >= d_interval.StartExpr() + interval_transfer_time.get(d_interval.name))
                            else:
                                self.model.Add(task_interval.StartExpr() >= d_interval.EndExpr())
                            # self.model.Add(task_interval.StartExpr() <= d_interval.EndExpr() + 720)

        # Ràng buộc due date
        for job_info in jobs:
            job_id = job_info.id
            if job_info.due_date is not None:
                if not job_info.tasks:
                    return {"error": "Data error: No operation in job %s" % job_id}
                last_task = job_info.tasks[-1]
                last_task_vars = [v for k, v in resource_intervals.items()
                                if k.startswith(f"{job_id}_T{len(job_info.tasks) - 1}")]
                for interval in last_task_vars:
                    self.model.Add(interval.EndExpr() <= job_info.due_date)

        # Tối ưu
        # Tối ưu hóa theo thời gian hoàn thành sớm nhất
        makespan = self.model.NewIntVar(0, horizon, "makespan")
        total_overtime = self.model.NewIntVar(0, horizon, "total_over_time")

        # Đảm bảo makespan lớn hơn hoặc bằng thời điểm kết thúc của tất cả các task
        for _, _, _, end, _, _ in all_tasks:
            self.model.Add(makespan >= end)
        #Set giá trị cho total_overtime
        self.model.Add(total_overtime == sum(overtimes))

        # Tối thiểu hóa thời gian hoàn thành
        # self.model.Minimize(makespan)
        match optimize:
            case 'makespan':
                # self.model.Minimize(5000*makespan + 1000*v + sum(total_start))
                self.model.Minimize(makespan)
                if constraints.minimize_idle_time:
                    self.model.Minimize(sum([machines_max_end[res_id] - sum(resource_duration[res_id]) for res_id in resource_intervals]) + makespan)
            case 'total_cost':
                self.model.Minimize(sum(cost_terms))
            case 'total_overtime':
                self.model.Minimize(5000*total_overtime + makespan + 0.01 *sum(total_start))

        # Giải bài toán
        solver = cp_model.CpSolver()
        #TODO lấy thông số chạy theo config
        solver.parameters.max_time_in_seconds = self.input_data.max_time_in_seconds or 60  # Giới hạn thời gian tìm kiếm
        solver.parameters.num_search_workers = 9  # Sử dụng nhiều CPU core
        status = solver.Solve(self.model)
        # best_makespan = solver.Value(makespan)
        # if constraints.minimize_idle_time:
        #     self.model.Add(makespan <= best_makespan)
        #     self.model.Minimize(sum([machines_max_end[res_id] - sum(resource_duration[res_id]) for res_id in resource_intervals]))
        #     status = solver.Solve(self.model)

        if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
            tasks = [
                {
                    "job_id": name.split("_")[0],
                    "name": name,
                    "task_id": name.replace(f"{name.split('_')[0]}_", ""),
                    "index": start.name.split('_')[4],
                    "resource": res_id,
                    "resource_group": resources_dict[res_id].resource_group,
                    "start": solver.Value(start),
                    "end": solver.Value(end),
                    "quantity_on_res": math.floor((solver.Value(end) - solver.Value(start)) * all_capacities.get(start.name, 0)),
                    "task_on_resource": solver.Value(task_on_resource)
                }
                for name, res_id, start, end, quantity_on_res, task_on_resource in all_tasks
                if solver.Value(task_on_resource)== 1 and solver.Value(end) > solver.Value(start) #Chỉ lấy các task được gán cho máy
            ]
            return {
                "status": "success",
                "schedule": {
                    "tasks": tasks,
                    "makespan": solver.Value(makespan),
                    "total_cost": sum([item.get("cost") * solver.Value(item["duration_var"]) for item in cost_info]),
                    "total_overtime": solver.Value(total_overtime),
                    "soft_params": {"violations_due_date": 0},
                    "actual_runtime": solver.WallTime()
                }
            }
        else:
            return {"error": "No solution found"}


