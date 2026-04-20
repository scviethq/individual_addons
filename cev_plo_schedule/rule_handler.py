from typing import Dict, List, Tuple, Callable
from ortools.sat.python import cp_model
from datetime import datetime

def handle_assignment_must_assign(**kwargs):
    """Xử lý ràng buộc phải gán task cho resource cụ thể"""
    model = kwargs['model']
    rule = kwargs['rule']
    jobs = kwargs['jobs']
    resource_selection_vars = kwargs['resource_selection_vars']
    
    rule_resources = rule.get("applyTo", {}).get("resources", [])
    rule_tasks = rule.get("applyTo", {}).get("task", [])
    
    res_id = rule_resources[0] if rule_resources else None
    task_name = rule_tasks[0] if rule_tasks else None
    
    if not res_id or not task_name:
        return

    for job_id, job_info in jobs.items():
        for task in job_info["tasks"]:
            if task["code"] == task_name:
                var_task_name = f"{job_info.get('name', job_id)}_{task_name}"
                for name, res_vars in resource_selection_vars.items():
                    if var_task_name == name:
                        for i, var in enumerate(res_vars):
                            if var.name.split("_")[-1] == res_id:
                                model.Add(var == 1)

def handle_assignment_must_not_assign(**kwargs):
    """Xử lý ràng buộc không được gán task cho resource cụ thể"""
    model = kwargs['model']
    rule = kwargs['rule']
    jobs = kwargs['jobs']
    resource_selection_vars = kwargs['resource_selection_vars']
    
    rule_resources = rule.get("applyTo", {}).get("resources", [])
    rule_tasks = rule.get("applyTo", {}).get("task", [])
    
    for res_id in rule_resources:
        for task_name in rule_tasks:
            for job_id, job_info in jobs.items():
                for task in job_info["tasks"]:
                    if task["code"] == task_name:
                        var_task_name = f"{job_info.get('name', job_id)}_{task_name}"
                        for name, res_vars in resource_selection_vars.items():
                            if var_task_name == name:
                                for i, var in enumerate(res_vars):
                                    if var.name.split("_")[-1] == res_id:
                                        model.Add(var == 0)

def handle_timing_start_before(**kwargs):
    """Xử lý ràng buộc task phải bắt đầu trước thời điểm cụ thể"""
    model = kwargs['model']
    rule = kwargs['rule']
    jobs = kwargs['jobs']
    all_tasks = kwargs['all_tasks']
    start_time = kwargs.get('start_time', datetime(2025, 5, 1, 8, 0, 0))
    
    rule_tasks = rule.get("applyTo", {}).get("task", [])
    time_value = rule.get("value")
    target_time = datetime.fromisoformat(time_value)
    minutes_since_reference = int((target_time - start_time).total_seconds() / 60)

    for task_name in rule_tasks:
        for job_id, job_info in jobs.items():
            for task in job_info["tasks"]:
                if task["code"] == task_name:
                    var_task_name = f"{job_info.get('name', job_id)}_{task_name}"
                    for name, _, start, _, _ in all_tasks:
                        if var_task_name == name:
                            model.Add(start < minutes_since_reference)

def handle_timing_start_after(**kwargs):
    """Xử lý ràng buộc task phải bắt đầu sau thời điểm cụ thể"""
    model = kwargs['model']
    rule = kwargs['rule']
    jobs = kwargs['jobs']
    all_tasks = kwargs['all_tasks']
    start_time = kwargs.get('start_time', datetime(2025, 5, 1, 8, 0, 0))
    
    rule_tasks = rule.get("applyTo", {}).get("task", [])
    time_value = rule.get("value")
    target_time = datetime.fromisoformat(time_value)
    minutes_since_reference = int((target_time - start_time).total_seconds() / 60)

    for task_name in rule_tasks:
        for job_id, job_info in jobs.items():
            for task in job_info["tasks"]:
                if task["code"] == task_name:
                    var_task_name = f"{job_info.get('name', job_id)}_{task_name}"
                    for name, _, start, _, _ in all_tasks:
                        if var_task_name == name:
                            model.Add(start > minutes_since_reference)

def handle_timing_end_before(**kwargs):
    """Xử lý ràng buộc task phải kết thúc trước thời điểm cụ thể"""
    model = kwargs['model']
    rule = kwargs['rule']
    jobs = kwargs['jobs']
    all_tasks = kwargs['all_tasks']
    start_time = kwargs.get('start_time', datetime(2025, 5, 1, 8, 0, 0))
    
    rule_tasks = rule.get("applyTo", {}).get("task", [])
    time_value = rule.get("value")
    target_time = datetime.fromisoformat(time_value)
    minutes_since_reference = int((target_time - start_time).total_seconds() / 60)

    for task_name in rule_tasks:
        for job_id, job_info in jobs.items():
            for task in job_info["tasks"]:
                if task["code"] == task_name:
                    var_task_name = f"{job_info.get('name', job_id)}_{task_name}"
                    for name, _, _, end, _ in all_tasks:
                        if var_task_name == name:
                            model.Add(end < minutes_since_reference)

def handle_timing_end_after(**kwargs):
    """Xử lý ràng buộc task phải kết thúc sau thời điểm cụ thể"""
    model = kwargs['model']
    rule = kwargs['rule']
    jobs = kwargs['jobs']
    all_tasks = kwargs['all_tasks']
    start_time = kwargs.get('start_time', datetime(2025, 5, 1, 8, 0, 0))
    
    rule_tasks = rule.get("applyTo", {}).get("task", [])
    time_value = rule.get("value")
    target_time = datetime.fromisoformat(time_value)
    minutes_since_reference = int((target_time - start_time).total_seconds() / 60)

    for task_name in rule_tasks:
        for job_id, job_info in jobs.items():
            for task in job_info["tasks"]:
                if task["code"] == task_name:
                    var_task_name = f"{job_info.get('name', job_id)}_{task_name}"
                    for name, _, _, end, _ in all_tasks:
                        if var_task_name == name:
                            model.Add(end > minutes_since_reference)

def handle_timing_start_at(**kwargs):
    """Xử lý ràng buộc task phải bắt đầu tại thời điểm cụ thể"""
    model = kwargs['model']
    rule = kwargs['rule']
    jobs = kwargs['jobs']
    all_tasks = kwargs['all_tasks']
    start_time = kwargs.get('start_time', datetime(2025, 5, 1, 8, 0, 0))
    
    rule_tasks = rule.get("applyTo", {}).get("task", [])
    time_value = rule.get("value")
    target_time = datetime.fromisoformat(time_value)
    minutes_since_reference = int((target_time - start_time).total_seconds() / 60)

    for task_name in rule_tasks:
        for job_id, job_info in jobs.items():
            for task in job_info["tasks"]:
                if task["code"] == task_name:
                    var_task_name = f"{job_info.get('name', job_id)}_{task_name}"
                    for name, _, start, _, _ in all_tasks:
                        if var_task_name == name:
                            model.Add(start == minutes_since_reference)

def handle_overlap_mutual_exclusion(**kwargs):
    """Xử lý ràng buộc các resource không được hoạt động đồng thời"""
    model = kwargs['model']
    rule = kwargs['rule']
    resource_intervals = kwargs['resource_intervals']
    
    rule_resources = rule.get("applyTo", {}).get("resources", [])
    if len(rule_resources) < 2:
        return

    mutual_exclusion_intervals = []
    for res_id in rule_resources:
        if res_id in resource_intervals:
            mutual_exclusion_intervals.extend(resource_intervals[res_id])

    if mutual_exclusion_intervals:
        model.AddNoOverlap(mutual_exclusion_intervals)

# Ánh xạ dispatcher
rule_dispatcher: Dict[Tuple[str, str], Callable] = {
    ("assignment", "must_assign"): handle_assignment_must_assign,
    ("assignment", "must_not_assign"): handle_assignment_must_not_assign,
    ("timing", "start_at"): handle_timing_start_at,
    ("timing", "start_before"): handle_timing_start_before,
    ("timing", "start_after"): handle_timing_start_after,
    ("timing", "end_before"): handle_timing_end_before,
    ("timing", "end_after"): handle_timing_end_after,
    ("overlap", "mutual_exclusion"): handle_overlap_mutual_exclusion,
}

def handle_rule(**kwargs):
    """Xử lý rule dựa trên loại và ràng buộc của nó"""
    rule = kwargs['rule']
    rule_type = rule.get("type")
    constraint = rule.get("constraints")
    
    handler = rule_dispatcher.get((rule_type, constraint))
    if handler:
        handler(**kwargs) 