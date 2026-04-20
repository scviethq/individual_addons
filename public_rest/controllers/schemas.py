from pydantic import BaseModel
from typing import List, Dict, Optional, Any
from datetime import date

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