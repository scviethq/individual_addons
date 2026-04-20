# -*- coding: utf-8 -*-

from pydantic import BaseModel, ConfigDict, Field


class NaiveOrmModel(BaseModel):
    model_config: ConfigDict = ConfigDict(from_attributes=True)


class ResourceInfo(NaiveOrmModel):
    id: int
    name: str
    type: str = Field(default=None, alias="resource_type")


class ResourceSearchParam(BaseModel):
    id: int = None
    name: str = None
    type: str = None