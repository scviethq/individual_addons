from ortools.sat.python import cp_model
from .rule_handler import handle_rule
import math
from typing import Dict, List, Tuple, Callable


class CevApsScheduler:
    def __init__(self, input_data):
        self.input_data = input_data
        self.model = cp_model.CpModel()

    def schedule(self):
        # Implement scheduling logic using Google OR-Tools
        # Example: Create variables, constraints, and solve the model
        # This is a placeholder for the actual scheduling logic
        if not self.input_data:
            return None
        # Kiểm tra cấu trúc dữ liệu đầu vào
        try:
            import json
            data = json.loads(self.input_data)
                    
        except (ValueError, TypeError):
            # Dữ liệu không phải là JSON hợp lệ
            return None
        central_resource_type = data.get('central_resource_type', '')
        resources = central_resource_type and [r for r in data.get('resources', []) if r.get('type') == central_resource_type] or data.get('resources', [])
        jobs = data.get('jobs', [])
        rules = data.get('rules', [])
        horizon = data.get('horizon', [])
        start_time = data.get('start_time', '2025-05-01 00:00:00')

        resource_groups: Dict[str, List[str]] = {}
        resources_dict = {}
        for res_info in resources:
            res_id = res_info.get('id')
            resources_dict[res_id] = res_info
            res_type = res_info["resource_type"]
            if res_type not in resource_groups:
                resource_groups[res_type] = []
            resource_groups[res_type].append(res_id)

        # Lưu các interval cho từng resource
        resource_intervals = {res.get("id"): [] for res in resources}
        all_tasks = []
        cost_terms = []

        for job_info in jobs:
            job_id = job_info.get('id')
            previous_ends = None
            for task_id, task in enumerate(job_info["tasks"]):
                name = f"{job_info.get('name', job_id)}_{task['code']}"
                item_code = job_info.get('item_code')
                item_capacity_dict={}
                if item_code:
                    item_capacity = [item_capacity for item_capacity in data.get('item_capacities', []) if item_capacity.get('item_code') == item_code]
                    for ic in item_capacity:
                        item_capacity_dict[ic.get('resource_code')] = ic

                # Tìm tất cả resource phù hợp với loại yêu cầu
                available_resources = task.avail_resources
                if not available_resources:
                    raise ValueError(f"No available resources for type {task['resource_type']}")

                # Tạo biến cho mỗi resource có thể
                task_intervals = []  # Lưu các interval của task này
                # task_assigned = model.NewBoolVar(f"task_assigned_{name}")  # Biến kiểm tra task có được gán hay không
                quantity_vars = []  # Lưu biến số lượng sản phẩm trên mỗi máy

                for res_id in available_resources:
                    res_info = resources_dict[res_id]
                    # Tạo biến cho số lượng sản phẩm trên máy này
                    quantity_on_res = self.model.NewIntVar(0, job_info["quantity"], f"quantity_{name}_{res_id}")
                    quantity_vars.append(quantity_on_res)
                    # Đảm bảo số lượng sản phẩm trên mỗi máy phải bằng yêu cầu của job
                    # hoặc bằng 0 (không sử dụng máy này)
                    request_quantity = job_info["quantity"]

                    # Tính thời gian xử lý dựa trên tốc độ của máy
                    # Làm tròn lên, lấy nguyên - nếu lấy số thực sẽ tăng không gian trạng thái quá nhiều.
                    processing_speed = int(res_info.get("processing_speed", 1.0) * 100)
                    processing_time = self.model.NewIntVar(0, horizon, f"proc_time_{name}_{res_id}")
                    self.model.AddDivisionEquality(processing_time, quantity_on_res * processing_speed, 100)
                    # Tạo biến để kiểm tra xem task có được thực hiện trên máy này không
                    task_on_resource = self.model.NewBoolVar(f"task_on_{name}_{res_id}")

                    # Nếu quantity_on_res  = request_quatity thì task_on_resource = True, ngược lại task_on_resource = False
                    self.model.Add(quantity_on_res == request_quantity).OnlyEnforceIf(task_on_resource)
                    self.model.Add(quantity_on_res == 0).OnlyEnforceIf(task_on_resource.Not())

                    setup_time = res_info["setup_time"]
                    res_duration = self.model.NewIntVar(0, horizon, f"duration_{name}_{res_id}")
                    # Nếu task không được cấp cho máy thì res_duration = 0, ngược lại res_duration = processing_time + setup_time
                    self.model.Add(res_duration == 0).OnlyEnforceIf(task_on_resource.Not())
                    item_capacity_value = item_capacity_dict.get(res_id)
                    if item_capacity_value and (item_capacity_value.get('duration') or item_capacity_value.get('capacity')):
                        item_duration = item_capacity_value.get('duration',0)
                        item_capacity = item_capacity_value.get('capacity',0)
                        map_duration = item_duration * 60 or math.ceil(request_quantity / item_capacity *60)
                        self.model.Add(res_duration == int(map_duration + item_capacity_value.get('setup_time',0) + item_capacity_value.get('lag_time',0))).OnlyEnforceIf(task_on_resource)
                    else:
                        self.model.Add(res_duration == processing_time + int(setup_time)).OnlyEnforceIf(task_on_resource)

                    # Thêm biến này vào danh sách để đảm bảo chỉ một máy được chọn cho task này
                    if 'resource_selection_vars' not in locals():
                        resource_selection_vars = {}

                    if name not in resource_selection_vars:
                        resource_selection_vars[name] = []

                    resource_selection_vars[name].append(task_on_resource)

                    # Sau khi thêm tất cả các biến cho task này, đảm bảo chỉ một máy được chọn
                    if res_id == available_resources[-1]:  # Nếu đây là máy cuối cùng trong danh sách
                        self.model.Add(sum(resource_selection_vars[name]) == 1)  # Chỉ một máy được chọn

                    start = self.model.NewIntVar(0, horizon, f"start_{name}_{res_id}")
                    end = self.model.NewIntVar(0, horizon, f"end_{name}_{res_id}")

                    # Thêm interval cho resource
                    interval = self.model.NewIntervalVar(start, res_duration, end, f"int_{name}_{res_id}")
                    resource_intervals[res_id].append(interval)
                    task_intervals.append(interval)
                    cost_terms.append(resources_dict[res_id]["cost"] * res_duration)

                    # Thêm ràng buộc thứ tự công đoạn
                    if previous_ends is not None:
                        for previous_end in previous_ends:
                            self.model.Add(start >= previous_end.EndExpr())

                    all_tasks.append((name, res_id, start, end, quantity_on_res))

                # Cập nhật previous_end là thời gian kết thúc của task
                if task_intervals:
                    previous_ends = task_intervals

        # External Rules
        for rule in rules:
            handle_rule(
                model=self.model,
                rule=rule,
                jobs=jobs,
                resources=resources,
                resource_intervals=resource_intervals,
                resource_selection_vars=resource_selection_vars,
                all_tasks=all_tasks,
                start_time=start_time
            )

        # Ràng buộc không trùng lịch trên cùng resource
        for res_id, intervals in resource_intervals.items():
            self.model.AddNoOverlap(intervals)

        # Ràng buộc lịch làm việc của resource
        for res_id, res_info in resources_dict.items():
            in_ranges = {}
            machine_ops = resource_intervals[res_id]  # Danh sách biến task trên resource
            for interval in machine_ops:
                ops_name = interval.name
                in_ranges[ops_name] = []
                for i, cal in enumerate(res_info["calendar"]):
                    start_time = cal['start_time']
                    end_time = cal['end_time']
                    in_range = self.model.NewBoolVar(f"calendar_{ops_name}_{i}")
                    self.model.Add(interval.StartExpr() >= start_time).OnlyEnforceIf(in_range)
                    self.model.Add(interval.StartExpr() < end_time).OnlyEnforceIf(in_range)
                    self.model.Add(interval.EndExpr() <= end_time + 10).OnlyEnforceIf(
                        in_range)  # Thời gian kết thúc chỉ được vượt ca 30 phút
                    in_ranges[ops_name].append(in_range)
                if len(in_ranges[ops_name]) > 0:
                    self.model.Add(sum(in_ranges[ops_name]) == 1)

        # Ràng buộc due date
        for job_info in jobs:
            job_id = job_info.get("id")
            if job_info.get("due_date") is not None:
                last_task = job_info["tasks"][-1]
                last_task_vars = [v for k, v in resource_intervals.items()
                                if k.startswith(f"{job_id}_T{len(job_info['tasks']) - 1}")]
                for interval in last_task_vars:
                    self.model.Add(interval.EndExpr() <= job_info["due_date"])

        # Tối ưu
        # Tối ưu hóa theo thời gian hoàn thành sớm nhất
        makespan = self.model.NewIntVar(0, horizon, "makespan")

        # Đảm bảo makespan lớn hơn hoặc bằng thời điểm kết thúc của tất cả các task
        for _, _, _, end, _ in all_tasks:
            self.model.Add(makespan >= end)

        # Tối thiểu hóa thời gian hoàn thành
        self.model.Minimize(makespan)

        # Giải bài toán
        solver = cp_model.CpSolver()
        # solver.parameters.max_time_in_seconds = 600  # Giới hạn thời gian tìm kiếm
        solver.parameters.num_search_workers = 4  # Sử dụng nhiều CPU core
        status = solver.Solve(self.model)
        # In ra thông tin về trạng thái giải
        print(f"Trạng thái giải: {solver.StatusName(status)}")

        if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
            schedule = {
                "total_cost": solver.Value(makespan),
                "tasks": []
            }

            for name, res_id, start, end, quantity_on_res in all_tasks:
                if solver.Value(quantity_on_res) > 0:  # Chỉ lấy các task được gán solver.Value(start) > 0 and
                    schedule["tasks"].append({
                        "name": name,
                        "job_id": name.split("_")[0],
                        "task_id": name.replace(f"{name.split('_')[0]}_", ""),
                        "resource": res_id,
                        "start": solver.Value(start),
                        "end": solver.Value(end),
                        "quantity_on_res": solver.Value(quantity_on_res)
                    })

            # Chuyển đổi schedule thành dict để có thể chuyển đổi thành JSON
            schedule_dict = {
                "tasks": [
                    {
                        "job_id": task["job_id"],
                        "name": task["name"],
                        "task_id": task["task_id"],
                        "resource": task["resource"],
                        "start": task["start"],
                        "end": task["end"],
                        "quantity_on_res": task["quantity_on_res"]
                    } for task in schedule["tasks"]
                ],
                "makespan": solver.Value(makespan),
                "total_cost": solver.Value(makespan)
            }

            return {
                "status": "success",
                "schedule": schedule_dict,
                "resources": resources,
                "jobs": jobs,
                "rules": rules
            }
        else:
            return {"error": "No solution found"}
    # status = solver.Solve(self.model)

    # if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
    #     # Extract and return the scheduling results
    #     return self.extract_results(solver)
    # else:
    #     return None

    # def extract_results(self, solver):
    #     # Extract results from the solver
    #     # This is a placeholder for the actual result extraction logic
    #     results = {}
    #     return results 