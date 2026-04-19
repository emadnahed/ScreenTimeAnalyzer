"""Category-related schemas."""

from typing import Optional

from pydantic import BaseModel, Field


class CategoryBase(BaseModel):
    """Base category schema."""

    name: str = Field(..., min_length=1, max_length=50)
    color: str = Field(default="#6366f1", pattern="^#[0-9a-fA-F]{6}$")
    icon: str = Field(default="folder", max_length=50)


class CategoryCreate(CategoryBase):
    """Schema for creating a category."""

    pass


class CategoryUpdate(BaseModel):
    """Schema for updating a category."""

    name: Optional[str] = Field(None, min_length=1, max_length=50)
    color: Optional[str] = Field(None, pattern="^#[0-9a-fA-F]{6}$")
    icon: Optional[str] = Field(None, max_length=50)


class CategoryResponse(BaseModel):
    """Category response schema."""

    id: int
    name: str
    color: str
    icon: str
    is_default: bool
    sort_order: int


class AppMappingResponse(BaseModel):
    """App to category mapping response."""

    app_name: str
    category_id: int
    category_name: str
    category_color: str


class AssignAppRequest(BaseModel):
    """Request to assign an app to a category."""

    app_name: str
    category_id: int
