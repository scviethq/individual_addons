from pydantic import BaseModel
from typing import Dict, List, Tuple, Callable, Optional, Literal


class Calendar(BaseModel):
    start_time: int
    end_time: int

class Labor(BaseModel):
    id: str
    name: str
    calendar: List[Calendar]

class Item_Capacity(BaseModel):
    item_code: str
    # resource_code: str
    capacity: float
    setup_time: int
    cleanup_time: int

class Resource(BaseModel):
    id: str
    # resource_type: str
    resource_group: str
    type: str
    calendar: List[Calendar]
    cost: float
    capacity: float
    setup_time: float
    cleanup_time: float
    unit_range: int = 160
    labors: List[str]
    items_capacities: List[Item_Capacity]

class Task(BaseModel):
    code: str
    name: str
    resource_type: str
    release_time: int
    start_time: int
    end_time: int
    locked_keys: str
    avail_resources: List[str]
    depend_on_ids: List[str] = []
    duration: float

class Job(BaseModel):
    id: int
    name: str
    item_code: str
    quantity: int
    tasks: List[Task]
    due_date: int
    priority: int


class ApplyTo(BaseModel):
    resources: List[str]
    task: List[str]

class Constraints(BaseModel):
    start_soon: bool = False
    minimize_idle_time: bool = False
    after_release_date: bool = False
    # type: str
    # applyTo: ApplyTo
    # constraints: str
    # value: Optional[str] = None
    # unit: Optional[str] = ""

class InputData(BaseModel):
    resources: List[Resource]
    jobs: List[Job]
    horizon: int
    max_time_in_seconds: int = 60
    constraints: Constraints
    central_resource_type: str
    optimize: str = 'makespan'
    labors: List[Labor]