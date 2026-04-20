# -*- coding: utf-8 -*-
"""
Pydantic Models cho Product API

Sử dụng Pydantic v2 với các tính năng:
- Field validation
- Type hints
- Serialization/Deserialization
- OpenAPI schema generation
"""

from typing import Optional, List
from decimal import Decimal
from pydantic import BaseModel, Field, ConfigDict, field_validator


class CategoryInfo(BaseModel):
    """Product Category information"""
    model_config = ConfigDict(from_attributes=True)
    
    id: int = Field(description="Category ID")
    name: str = Field(description="Category name")


class UomInfo(BaseModel):
    """Unit of Measure information"""
    model_config = ConfigDict(from_attributes=True)
    
    id: int = Field(description="UOM ID")
    name: str = Field(description="UOM name")


class ProductCreate(BaseModel):
    """Model để tạo mới product"""
    model_config = ConfigDict(from_attributes=True)
    
    name: str = Field(..., min_length=1, max_length=255, description="Product name (required)")
    default_code: Optional[str] = Field(None, max_length=255, description="Internal Reference/SKU")
    barcode: Optional[str] = Field(None, max_length=255, description="Barcode")
    type: str = Field("consu", description="Product type: consu, service, product")
    categ_id: Optional[int] = Field(None, description="Product Category ID")
    list_price: Optional[Decimal] = Field(None, ge=0, description="Sale Price")
    standard_price: Optional[Decimal] = Field(None, ge=0, description="Cost Price")
    uom_id: Optional[int] = Field(None, description="Unit of Measure ID")
    uom_po_id: Optional[int] = Field(None, description="Purchase Unit of Measure ID")
    description: Optional[str] = Field(None, description="Product Description")
    description_sale: Optional[str] = Field(None, description="Sale Description")
    description_purchase: Optional[str] = Field(None, description="Purchase Description")
    sale_ok: bool = Field(True, description="Can be Sold")
    purchase_ok: bool = Field(True, description="Can be Purchased")
    active: bool = Field(True, description="Active")
    weight: Optional[Decimal] = Field(None, ge=0, description="Weight (kg)")
    volume: Optional[Decimal] = Field(None, ge=0, description="Volume (m³)")
    
    @field_validator('type')
    @classmethod
    def validate_type(cls, v):
        allowed_types = ['consu', 'service', 'product']
        if v not in allowed_types:
            raise ValueError(f'Product type must be one of: {", ".join(allowed_types)}')
        return v


class ProductUpdate(BaseModel):
    """Model để cập nhật product"""
    model_config = ConfigDict(from_attributes=True)
    
    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Product name")
    default_code: Optional[str] = Field(None, max_length=255, description="Internal Reference/SKU")
    barcode: Optional[str] = Field(None, max_length=255, description="Barcode")
    type: Optional[str] = Field(None, description="Product type: consu, service, product")
    categ_id: Optional[int] = Field(None, description="Product Category ID")
    list_price: Optional[Decimal] = Field(None, ge=0, description="Sale Price")
    standard_price: Optional[Decimal] = Field(None, ge=0, description="Cost Price")
    uom_id: Optional[int] = Field(None, description="Unit of Measure ID")
    uom_po_id: Optional[int] = Field(None, description="Purchase Unit of Measure ID")
    description: Optional[str] = Field(None, description="Product Description")
    description_sale: Optional[str] = Field(None, description="Sale Description")
    description_purchase: Optional[str] = Field(None, description="Purchase Description")
    sale_ok: Optional[bool] = Field(None, description="Can be Sold")
    purchase_ok: Optional[bool] = Field(None, description="Can be Purchased")
    active: Optional[bool] = Field(None, description="Active")
    weight: Optional[Decimal] = Field(None, ge=0, description="Weight (kg)")
    volume: Optional[Decimal] = Field(None, ge=0, description="Volume (m³)")
    
    @field_validator('type')
    @classmethod
    def validate_type(cls, v):
        if v is not None:
            allowed_types = ['consu', 'service', 'product']
            if v not in allowed_types:
                raise ValueError(f'Product type must be one of: {", ".join(allowed_types)}')
        return v


class ProductInfo(BaseModel):
    """Model để trả về thông tin product đầy đủ"""
    model_config = ConfigDict(from_attributes=True)
    
    id: int = Field(description="Product ID")
    name: str = Field(description="Product name")
    default_code: Optional[str] = Field(None, description="Internal Reference/SKU")
    barcode: Optional[str] = Field(None, description="Barcode")
    type: str = Field(description="Product type")
    categ_id: Optional[int] = Field(None, description="Product Category ID")
    category: Optional[CategoryInfo] = Field(None, description="Product Category information")
    list_price: Optional[Decimal] = Field(None, description="Sale Price")
    standard_price: Optional[Decimal] = Field(None, description="Cost Price")
    uom_id: Optional[int] = Field(None, description="Unit of Measure ID")
    uom: Optional[UomInfo] = Field(None, description="Unit of Measure information")
    uom_po_id: Optional[int] = Field(None, description="Purchase Unit of Measure ID")
    uom_po: Optional[UomInfo] = Field(None, description="Purchase Unit of Measure information")
    description: Optional[str] = Field(None, description="Product Description")
    description_sale: Optional[str] = Field(None, description="Sale Description")
    description_purchase: Optional[str] = Field(None, description="Purchase Description")
    sale_ok: bool = Field(description="Can be Sold")
    purchase_ok: bool = Field(description="Can be Purchased")
    active: bool = Field(description="Active")
    weight: Optional[Decimal] = Field(None, description="Weight (kg)")
    volume: Optional[Decimal] = Field(None, description="Volume (m³)")
    qty_available: Optional[Decimal] = Field(None, description="Quantity Available (if tracked)")
    create_date: Optional[str] = Field(None, description="Creation date (ISO format)")
    write_date: Optional[str] = Field(None, description="Last update date (ISO format)")
    
    @classmethod
    def from_orm(cls, obj):
        """Convert từ ORM object sang Pydantic model"""
        data = {
            'id': obj.id,
            'name': obj.name,
            'default_code': obj.default_code or None,
            'barcode': obj.barcode or None,
            'type': obj.type,
            'categ_id': obj.categ_id.id if obj.categ_id else None,
            'list_price': float(obj.list_price) if obj.list_price else None,
            'standard_price': float(obj.standard_price) if obj.standard_price else None,
            'uom_id': obj.uom_id.id if obj.uom_id else None,
            'uom_po_id': obj.uom_po_id.id if obj.uom_po_id else None,
            'description': obj.description or None,
            'description_sale': obj.description_sale or None,
            'description_purchase': obj.description_purchase or None,
            'sale_ok': obj.sale_ok,
            'purchase_ok': obj.purchase_ok,
            'active': obj.active,
            'weight': float(obj.weight) if obj.weight else None,
            'volume': float(obj.volume) if obj.volume else None,
            'create_date': obj.create_date.isoformat() if obj.create_date else None,
            'write_date': obj.write_date.isoformat() if obj.write_date else None,
        }
        
        # Add qty_available nếu có
        if hasattr(obj, 'qty_available'):
            data['qty_available'] = float(obj.qty_available) if obj.qty_available else None
        
        if obj.categ_id:
            data['category'] = CategoryInfo(id=obj.categ_id.id, name=obj.categ_id.name)
        
        if obj.uom_id:
            data['uom'] = UomInfo(id=obj.uom_id.id, name=obj.uom_id.name)
        
        if obj.uom_po_id:
            data['uom_po'] = UomInfo(id=obj.uom_po_id.id, name=obj.uom_po_id.name)
        
        return cls(**data)


class ProductShortInfo(BaseModel):
    """Model để trả về thông tin product ngắn gọn (dùng cho search)"""
    model_config = ConfigDict(from_attributes=True)
    
    id: int = Field(description="Product ID")
    name: str = Field(description="Product name")
    default_code: Optional[str] = Field(None, description="Internal Reference/SKU")
    barcode: Optional[str] = Field(None, description="Barcode")
    type: str = Field(description="Product type")
    list_price: Optional[Decimal] = Field(None, description="Sale Price")
    active: bool = Field(description="Active")
    
    @classmethod
    def from_orm(cls, obj):
        """Convert từ ORM object sang Pydantic model"""
        return cls(
            id=obj.id,
            name=obj.name,
            default_code=obj.default_code or None,
            barcode=obj.barcode or None,
            type=obj.type,
            list_price=float(obj.list_price) if obj.list_price else None,
            active=obj.active,
        )


class ProductSearchParam(BaseModel):
    """Model cho search parameters"""
    model_config = ConfigDict(from_attributes=True)
    
    name: Optional[str] = Field(None, max_length=255, description="Search by name (partial match)")
    default_code: Optional[str] = Field(None, max_length=255, description="Search by default_code (exact match)")
    barcode: Optional[str] = Field(None, max_length=255, description="Search by barcode (exact match)")
    type: Optional[str] = Field(None, description="Filter by type: consu, service, product")
    categ_id: Optional[int] = Field(None, description="Filter by category ID")
    sale_ok: Optional[bool] = Field(None, description="Filter by sale_ok")
    purchase_ok: Optional[bool] = Field(None, description="Filter by purchase_ok")
    active: Optional[bool] = Field(None, description="Filter by active")
    limit: int = Field(20, ge=1, le=100, description="Maximum number of results (1-100)")
    offset: int = Field(0, ge=0, description="Number of records to skip")
    
    @field_validator('type')
    @classmethod
    def validate_type(cls, v):
        if v is not None:
            allowed_types = ['consu', 'service', 'product']
            if v not in allowed_types:
                raise ValueError(f'Product type must be one of: {", ".join(allowed_types)}')
        return v


class ProductSearchResponse(BaseModel):
    """Model cho search response"""
    model_config = ConfigDict(from_attributes=True)
    
    count: int = Field(description="Total number of records matching the search")
    limit: int = Field(description="Maximum number of results per page")
    offset: int = Field(description="Number of records skipped")
    rows: List[ProductShortInfo] = Field(description="List of products")


class ProductDeleteResponse(BaseModel):
    """Model cho delete response"""
    model_config = ConfigDict(from_attributes=True)
    
    success: bool = Field(description="Whether the deletion was successful")
    message: str = Field(description="Response message")
    deleted_id: int = Field(description="ID of deleted product")


