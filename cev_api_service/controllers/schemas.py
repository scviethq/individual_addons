from pydantic import BaseModel, Field, field_validator, ConfigDict
from typing import List, Dict, Optional, Any
from datetime import date
from extendable_pydantic import ExtendableModelMeta


class ExtendableModel(BaseModel, metaclass=ExtendableModelMeta):
    model_config = ConfigDict(
        arbitrary_types_allowed=True,
        from_attributes=True,
        populate_by_name=True,
    )

class UomBase(ExtendableModel):
    name: str = Field(..., description="Tên UOM")
    external_code: str
    factor: float
    category: int = Field(description="{1: Unit, 2: Weight(kg), 4: Length(m), 6: Volume(m3)}")

class ProductBase(ExtendableModel):
    name: str
    external_code: str = Field(alias='external_code', description='Unique code from external')
    default_code: Optional[str]
    uom: UomBase

class ProductCreate(ProductBase):
    pass

class ProductSearchParam(ExtendableModel):
    id: int = None
    name: str = None
    external_code: str = None

class ProductUpdate(ExtendableModel):
    name: Optional[str]
    default_code: Optional[str]
    uom_id: Optional[int]

class ProductResponse(ExtendableModel):
    id: int
    name: str
    display_name: str = Field(..., alias="display_name")
    external_code: Optional[str] = Field(default=None, alias="external_code")

    #Pass case: external_code return False (boolean) - cannot validate
    @field_validator("external_code", mode="before")
    def convert_false_to_none(cls, v):
        if v is False:
            return None
        return v

class BomComponent(ExtendableModel):
    product: int
    quantity: float
    uom: int

class BomBase(ExtendableModel):
    product: int
    quantity: float = 1.0
    external_code: str
    type: str = "normal"

class BomOperation(ExtendableModel):
    name: str
    sequence: int
    workcenter: int
    duration: float

class BomCreate(BomBase):
    components: List[BomComponent]
    operations: List[BomOperation]


class BomResponse(BomBase):
    id: int
    name: str

class CapacityBase(ExtendableModel):
    product_id: int
    product_uom_id: int
    capacity: float
    setup_time: float = Field(default=0.0, alias='time_start')
    cleanup_time: float = Field(default=0.0, alias='time_stop')

class WorkcenterBase(ExtendableModel):
    name: str
    external_code: str
    default_capacity: float
    costs_hour: Optional[float]
    setup_time: float = Field(default=0.0, alias='time_start')
    cleanup_time: float = Field(default=0.0, alias='time_stop')
    capacity_ids: Optional[List[CapacityBase]] = None

class WorkcenterCreate(WorkcenterBase):
    pass

class WorkcenterSearchParam(ExtendableModel):
    id: int = None
    name: str = None

class WorkcenterResponse(WorkcenterBase):
    id: int
    name: str

#Demand
class DemandToStock(ExtendableModel):
    product: int = Field(..., alias='product_id')
    uom: int = Field(..., alias='product_uom_id')
    quantity: float = Field(default=0.0, alias='fullfill_qty')
    demand_date: date

class DemandToStockCreate(DemandToStock):
    scenario: int = Field(..., alias='mrp_area_id')

class StockDemandScenario(ExtendableModel):
    id: int = Field(..., alias='mrp_area_id')
    demands: List[DemandToStock]

class DemandToStockSearchParam(ExtendableModel):
    id: int = None
    scenario: int = None
    product: int = None
    date: date = None