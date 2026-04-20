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
        horizon = self.input_data.horizon

        resources_dict = {}
        for res_info in resources:
            res_id = res_info.id
            resources_dict[res_id] = res_info
            if not res_info.calendar:
                raise ValueError(f"Resource {res_id} has no calendar")

        # Lưu các interval cho từng resource
        resource_intervals = {res.id: [] for res in resources}
        resource_duration = {res.id: [] for res in resources}
        all_tasks = []
        inverse_index_tasks = {}
        task_name_to_code = {}  # Mapping từ task name sang task code
        cost_terms = []
        resource_selection_vars = {}
        task_intervals = {}
        all_capacities = {}
        total_part = 0
        interval_transfer_time = {}
        inverse_interval_apply = {}
        cost_info = []

        for job_info in jobs:
            for task in job_info.tasks:
                name = f"{job_info.id}_{task.code}"
                task.name = name
                item_code = job_info.item_code
                inverse_index_tasks[task.code] = task
                task_name_to_code[name] = task.code

                # Tìm tất cả resource phù hợp với loại yêu cầu
                available_resources = task.avail_resources
                if not available_resources:
                    return {"error": f"No available resources for type {task.resource_type}"}

                # Tạo biến cho mỗi resource có thể
                task_intervals[name] = []
                first_interval_dict = {}

                for res_id in available_resources:
                    res_info = resources_dict[res_id]
                    request_quantity = job_info.quantity
                    
                    # Tính thời gian xử lý dựa trên tốc độ của máy
                    capacity_mapping = [cap for cap in res_info.items_capacities if cap.item_code == item_code]
                    if capacity_mapping:
                        capacity_mapping = capacity_mapping[0]
                        setup_time = capacity_mapping.setup_time
                        cleanup_time = capacity_mapping.cleanup_time
                        capacity = capacity_mapping.capacity
                    else:
                        capacity_mapping = None
                        setup_time = res_info.setup_time
                        cleanup_time = res_info.cleanup_time
                        capacity = res_info.capacity
                    
                    processing_time = setup_time + cleanup_time + math.ceil(
                        math.ceil(request_quantity / capacity) * task.duration
                    )
                    
                    # Thời gian gối đầu cần thiết
                    transfer_time = 0
                    if task.transfer_qty:
                        transfer_time = setup_time + cleanup_time + math.ceil(
                            task.duration * task.transfer_qty / capacity
                        )
                    
                    # Tạo biến để kiểm tra xem task có được thực hiện trên máy này không
                    task_on_resource = self.model.NewBoolVar(f"task_on_{name}_{res_id}")
                    num_parts = math.ceil(processing_time / res_info.unit_range)
                    print(f"num_parts: {num_parts}")
                    total_part += num_parts
                    resource_durations = []
                    if name not in resource_selection_vars:
                        resource_selection_vars[name] = []
                    resource_selection_vars[name].append(task_on_resource)
                    # Sau khi thêm tất cả các biến cho task này, đảm bảo chỉ một máy được chọn
                    if res_id == available_resources[-1] and resource_selection_vars[name]:  # Nếu đây là máy cuối cùng trong danh sách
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
                        # Tính capacity dựa trên capacity_mapping hoặc res_info
                        task_capacity = (capacity_mapping.capacity / task.duration 
                                       if capacity_mapping 
                                       else res_info.capacity / task.duration)
                        all_capacities[start.name] = task_capacity
                        # if task.locked_keys and "date_start" in ast.literal_eval(task.locked_keys) and task.start_time:
                        #     self.model.Add(start == task.start_time).OnlyEnforceIf(task_on_resource)

                        # Thêm interval cho resource
                        interval = self.model.NewOptionalIntervalVar(start, part_duration, end, task_on_resource, f"int_{name}_{res_id}_{ip}")
                        if transfer_time:
                            interval_transfer_time[interval.name] = transfer_time
                        resource_intervals[res_id].append(interval)
                        task_intervals[name].append(interval)
                        cost_terms.append(resources_dict[res_id].cost * part_duration)

                        #Ràng buộc về due date của Job
                        # v = self.model.NewBoolVar("violate_constraint")
                        # self.model.Add(interval.EndExpr() <= job_info.due_date).OnlyEnforceIf(v.Not())

                        # Thêm ràng buộc thứ tự công đoạn
                        # if previous_ends is not None:
                        #     for previous_end in previous_ends:
                        #         self.model.Add(start >= previous_end.EndExpr())
                        if ip == 0:
                            self.model.Add(part_duration >= min(res_info.unit_range, int(processing_time))).OnlyEnforceIf(task_on_resource)
                            inverse_interval_apply[interval.name] = task_on_resource
                            first_interval_dict[f"{name}_{res_id}"] = interval
                        elif ip > 0:
                            f_interval = first_interval_dict[f"{name}_{res_id}"]
                            if f_interval:
                                self.model.Add(start >= f_interval.StartExpr()).OnlyEnforceIf(task_on_resource)
                        # self.model.Add(part_duration ==0 ).OnlyEnforceIf(task_on_resource.Not())

                        part_bool = self.model.NewBoolVar(f"part_bool_{name}_{ip}")
                        self.model.Add(part_duration == 0).OnlyEnforceIf(part_bool.Not())
                        self.model.Add(part_duration >= 60).OnlyEnforceIf(part_bool)
                        self.model.Add(part_bool == 0).OnlyEnforceIf(task_on_resource.Not())

                        all_tasks.append((name, res_id, start, end, task_on_resource))
                    # Đảm bảo thời gian nếu task được cấp phát trên resource
                    # self.model.Add(sum(resource_durations) <= int(processing_time) + (num_parts - 1)*(setup_time+ cleanup_time))
                    self.model.Add(sum(resource_durations) == int(int(processing_time) + (num_parts - 1)*(setup_time+ cleanup_time))).OnlyEnforceIf(task_on_resource)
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
            if resource_intervals[res_id]:
                self.model.AddMaxEquality(machine_end, [itv.EndExpr() for itv in resource_intervals[res_id]])
            else:
                self.model.Add(machine_end == 0)
            machines_max_end[res_id] = machine_end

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
                    # self.model.Add(in_range == 0).OnlyEnforceIf(task_on_resource.Not())
                    in_ranges[ops_name].append(in_range)
                if len(in_ranges[ops_name]) > 0:
                    self.model.Add(sum(in_ranges[ops_name]) == 1)


        # Ràng buộc thứ tự theo depend_on_ids
        for job_info in jobs:
            for task in job_info.tasks:
                depend_tasks = [inverse_index_tasks[t_code] for t_code in task.depend_on_ids]
                if not depend_tasks:
                    continue
                #lọc các task đầu:
                first_intervals = [inter for inter in task_intervals.get(f"{task.name}", []) if inter.name.endswith('_0')]
                for task_interval in first_intervals: #task_intervals.get(f"{task.name}", []):
                    for d_task in depend_tasks:
                        for d_interval in [di for di in task_intervals.get(f"{d_task.name}", []) if di.name.endswith('_0')]: #task_intervals.get(f"{d_task.name}", []):
                            # self.model.Add(task_interval.StartExpr() >= d_interval.EndExpr())
                            if interval_transfer_time.get(d_interval.name, 0):
                                # thời gian gối đầu với 2 interval được cấp phát
                                (self.model.Add(task_interval.StartExpr() >= d_interval.StartExpr() + int(interval_transfer_time[d_interval.name]))
                                 .OnlyEnforceIf([inverse_interval_apply[task_interval.name], inverse_interval_apply[d_interval.name]]))
                            else:
                                self.model.Add(task_interval.StartExpr() >= d_interval.EndExpr())
                            # self.model.Add(task_interval.StartExpr() <= d_interval.EndExpr() + 720)

        # Tối ưu
        # Tối ưu hóa theo thời gian hoàn thành sớm nhất
        makespan = self.model.NewIntVar(0, horizon, "makespan")
        total_overtime = self.model.NewIntVar(0, horizon, "total_over_time")

        # Đảm bảo makespan lớn hơn hoặc bằng thời điểm kết thúc của tất cả các task
        for _, _, _, end, _ in all_tasks:
            self.model.Add(makespan >= end)
        
        # Tính toán overtime (nếu cần)
        # TODO: Implement logic tính overtime dựa trên calendar
        self.model.Add(total_overtime == 0)

        # Tối thiểu hóa thời gian hoàn thành
        match optimize:
            case 'makespan':
                if constraints and constraints.minimize_idle_time:
                    # Tối ưu cả makespan và idle time
                    idle_time = sum([
                        machines_max_end[res_id] - sum(resource_duration[res_id]) 
                        for res_id in resource_intervals
                    ])
                    self.model.Minimize(makespan + idle_time)
                else:
                    self.model.Minimize(makespan)
            case 'total_cost':
                self.model.Minimize(sum(cost_terms))
            case 'total_overtime':
                # TODO: Implement total_start nếu cần
                self.model.Minimize(5000 * total_overtime + makespan)

        solver = cp_model.CpSolver()
        #TODO lấy thông số chạy theo config
        solver.parameters.max_time_in_seconds = self.input_data.max_time_in_seconds or 60  # Giới hạn thời gian tìm kiếm
        solver.parameters.num_search_workers = 1  # Sử dụng nhiều CPU core
        # solver.parameters.log_search_progress = True
        solver.parameters.max_memory_in_mb = 1500
        # solver.parameters.cp_model_presolve = True
        status = solver.Solve(self.model)

        print(f"total part: {total_part}")
        if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
            tasks = [
                {
                    "job_id": name.split("_")[0],
                    "name": name,
                    "task_id": task_name_to_code.get(name, name.split("_", 1)[1] if "_" in name else name),
                    "index": start.name.split('_')[4] if len(start.name.split('_')) > 4 else "0",
                    "resource": res_id,
                    "resource_group": resources_dict[res_id].resource_group,
                    "start": solver.Value(start),
                    "end": solver.Value(end),
                    "quantity_on_res": math.floor((solver.Value(end) - solver.Value(start)) * all_capacities.get(start.name, 0)),
                    "task_on_resource": solver.Value(task_on_resource)
                }
                for name, res_id, start, end, task_on_resource in all_tasks
                if solver.Value(task_on_resource) == 1 and solver.Value(end) > solver.Value(start)
            ]
            return {
                "status": "success",
                "schedule": {
                    "tasks": tasks,
                    "makespan": solver.Value(makespan),
                    "total_cost": sum([item.get("cost") * solver.Value(item["duration_var"]) for item in cost_info]),
                    "total_overtime": solver.Value(total_overtime),
                    "soft_params": {"violations_due_date": 0}, #solver.Value(v)
                    "actual_runtime": solver.WallTime()
                }
            }
        else:
            # proto = self.model.Proto()
            # for i, v in enumerate(proto.variables):
            #     print(i, v.name, v.domain)
            return {"error": "No solution found"}
