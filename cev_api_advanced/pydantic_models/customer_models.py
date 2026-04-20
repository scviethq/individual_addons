# -*- coding: utf-8 -*-
"""
Pydantic Models cho Customer API

Sử dụng Pydantic v2 với các tính năng:
- Field validation
- Type hints
- Serialization/Deserialization
- OpenAPI schema generation
"""

from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict, field_validator


class CountryInfo(BaseModel):
    """Country information"""
    model_config = ConfigDict(from_attributes=True)
    
    id: int = Field(description="Country ID")
    name: str = Field(description="Country name")


class StateInfo(BaseModel):
    """State/Province information"""
    model_config = ConfigDict(from_attributes=True)
    
    id: int = Field(description="State ID")
    name: str = Field(description="State name")


class CustomerCreate(BaseModel):
    """Model để tạo mới customer"""
    model_config = ConfigDict(from_attributes=True)
    
    name: str = Field(..., min_length=1, max_length=255, description="Customer name (required)")
    email: Optional[str] = Field(None, max_length=255, description="Email address")
    phone: Optional[str] = Field(None, max_length=32, description="Phone number")
    mobile: Optional[str] = Field(None, max_length=32, description="Mobile number")
    street: Optional[str] = Field(None, max_length=255, description="Street address")
    street2: Optional[str] = Field(None, max_length=255, description="Street address 2")
    city: Optional[str] = Field(None, max_length=255, description="City")
    zip: Optional[str] = Field(None, max_length=24, description="ZIP/Postal code")
    country_id: Optional[int] = Field(None, description="Country ID")
    state_id: Optional[int] = Field(None, description="State/Province ID")
    is_company: bool = Field(False, description="Is company")
    comment: Optional[str] = Field(None, description="Notes/Comments")
    
    @field_validator('email')
    @classmethod
    def validate_email(cls, v):
        if v and '@' not in v:
            raise ValueError('Invalid email format')
        return v


class CustomerUpdate(BaseModel):
    """Model để cập nhật customer"""
    model_config = ConfigDict(from_attributes=True)
    
    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Customer name")
    email: Optional[str] = Field(None, max_length=255, description="Email address")
    phone: Optional[str] = Field(None, max_length=32, description="Phone number")
    mobile: Optional[str] = Field(None, max_length=32, description="Mobile number")
    street: Optional[str] = Field(None, max_length=255, description="Street address")
    street2: Optional[str] = Field(None, max_length=255, description="Street address 2")
    city: Optional[str] = Field(None, max_length=255, description="City")
    zip: Optional[str] = Field(None, max_length=24, description="ZIP/Postal code")
    country_id: Optional[int] = Field(None, description="Country ID")
    state_id: Optional[int] = Field(None, description="State/Province ID")
    is_company: Optional[bool] = Field(None, description="Is company")
    comment: Optional[str] = Field(None, description="Notes/Comments")
    
    @field_validator('email')
    @classmethod
    def validate_email(cls, v):
        if v and '@' not in v:
            raise ValueError('Invalid email format')
        return v


class CustomerInfo(BaseModel):
    """Model để trả về thông tin customer"""
    model_config = ConfigDict(from_attributes=True)
    
    id: int = Field(description="Customer ID")
    name: str = Field(description="Customer name")
    email: Optional[str] = Field(None, description="Email address")
    phone: Optional[str] = Field(None, description="Phone number")
    mobile: Optional[str] = Field(None, description="Mobile number")
    street: Optional[str] = Field(None, description="Street address")
    street2: Optional[str] = Field(None, description="Street address 2")
    city: Optional[str] = Field(None, description="City")
    zip: Optional[str] = Field(None, description="ZIP/Postal code")
    country: Optional[CountryInfo] = Field(None, description="Country information")
    state: Optional[StateInfo] = Field(None, description="State/Province information")
    is_company: bool = Field(description="Is company")
    comment: Optional[str] = Field(None, description="Notes/Comments")
    create_date: Optional[str] = Field(None, description="Creation date (ISO format)")
    write_date: Optional[str] = Field(None, description="Last update date (ISO format)")
    
    @classmethod
    def from_orm(cls, obj):
        """Convert từ ORM object sang Pydantic model"""
        data = {
            'id': obj.id,
            'name': obj.name,
            'email': obj.email or None,
            'phone': obj.phone or None,
            'mobile': obj.mobile or None,
            'street': obj.street or None,
            'street2': obj.street2 or None,
            'city': obj.city or None,
            'zip': obj.zip or None,
            'is_company': obj.is_company,
            'comment': obj.comment or None,
            'create_date': obj.create_date.isoformat() if obj.create_date else None,
            'write_date': obj.write_date.isoformat() if obj.write_date else None,
        }
        
        if obj.country_id:
            data['country'] = CountryInfo(id=obj.country_id.id, name=obj.country_id.name)
        
        if obj.state_id:
            data['state'] = StateInfo(id=obj.state_id.id, name=obj.state_id.name)
        
        return cls(**data)


class CustomerShortInfo(BaseModel):
    """Model để trả về thông tin customer ngắn gọn (dùng cho search)"""
    model_config = ConfigDict(from_attributes=True)
    
    id: int = Field(description="Customer ID")
    name: str = Field(description="Customer name")
    email: Optional[str] = Field(None, description="Email address")
    phone: Optional[str] = Field(None, description="Phone number")
    city: Optional[str] = Field(None, description="City")
    is_company: bool = Field(description="Is company")
    
    @classmethod
    def from_orm(cls, obj):
        """Convert từ ORM object sang Pydantic model"""
        return cls(
            id=obj.id,
            name=obj.name,
            email=obj.email or None,
            phone=obj.phone or None,
            city=obj.city or None,
            is_company=obj.is_company,
        )


class CustomerSearchParam(BaseModel):
    """Model cho search parameters"""
    model_config = ConfigDict(from_attributes=True)
    
    name: Optional[str] = Field(None, max_length=255, description="Search by name (partial match)")
    email: Optional[str] = Field(None, max_length=255, description="Search by email (exact match)")
    phone: Optional[str] = Field(None, max_length=32, description="Search by phone")
    city: Optional[str] = Field(None, max_length=255, description="Search by city")
    country_id: Optional[int] = Field(None, description="Filter by country ID")
    state_id: Optional[int] = Field(None, description="Filter by state ID")
    is_company: Optional[bool] = Field(None, description="Filter by is_company")
    limit: int = Field(20, ge=1, le=100, description="Maximum number of results (1-100)")
    offset: int = Field(0, ge=0, description="Number of records to skip")


class CustomerSearchResponse(BaseModel):
    """Model cho search response"""
    model_config = ConfigDict(from_attributes=True)
    
    count: int = Field(description="Total number of records matching the search")
    limit: int = Field(description="Maximum number of results per page")
    offset: int = Field(description="Number of records skipped")
    rows: List[CustomerShortInfo] = Field(description="List of customers")


class CustomerDeleteResponse(BaseModel):
    """Model cho delete response"""
    model_config = ConfigDict(from_attributes=True)
    
    success: bool = Field(description="Whether the deletion was successful")
    message: str = Field(description="Response message")
    deleted_id: int = Field(description="ID of deleted customer")

