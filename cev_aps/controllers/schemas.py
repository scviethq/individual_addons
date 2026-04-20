from pydantic import BaseModel
from typing import List, Dict, Optional, Any
from datetime import date

class ResourceSchema(BaseModel):
    type: str
    resource_type: str
    calendar: List[List[int]]
    cost: float
    capacity: Optional[float] = None
    setup_time: Optional[float] = None
    processing_speed: Optional[float] = None
    skills: Optional[List[str]] = None
    compatible_machines: Optional[List[str]] = None

class RequiredResourceSchema(BaseModel):
    type: str
    quantity: int
    skills: Optional[List[str]] = None

class TaskSchema(BaseModel):
    code: str
    required_resources: Dict[str, Any]
    duration: float
    setup_time: float

class JobSchema(BaseModel):
    name: str
    quantity: int
    tasks: List[TaskSchema]
    due_date: int
    priority: int

class RuleSchema(BaseModel):
    type: str
    applyTo: Dict[str, Any]
    constraints: str
    value: Optional[Any] = None

class SessionImportSchema(BaseModel):
    resources: Dict[str, ResourceSchema]
    jobs: Dict[str, JobSchema]
    rules: List[RuleSchema]
    horizon: int
    start_time: str
    is_persistent: bool


class InputParam(BaseModel):
    products: List[int]
    warehouse: int
    startdate: date
    enddate: date

class OutputItem(BaseModel):
    product_id: int
    demand_date: date
    demand_qty: float

class OutputData(BaseModel):
    items: List[OutputItem]