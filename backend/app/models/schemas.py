"""
Pydantic models for API request/response schemas
"""
from pydantic import BaseModel, Field
from typing import List, Optional


class HealthResponse(BaseModel):
    """Health check response"""
    status: str = "healthy"


class RecommendRequest(BaseModel):
    """Request body for recommendation endpoint"""
    query: str = Field(..., description="Job description or natural language query")


class AssessmentRecommendation(BaseModel):
    """Single assessment recommendation"""
    name: str = Field(..., description="Name of the assessment")
    url: str = Field(..., description="URL to the assessment in SHL catalog")
    type: Optional[List[str]] = Field(default=None, description="Assessment type (K, P, A, B, S)")
    duration: Optional[str] = Field(default=None, description="Estimated duration")
    description: Optional[str] = Field(default=None, description="Brief description")
    remote_testing: Optional[bool] = Field(default=None, description="Supports remote testing")
    adaptive_testing: Optional[bool] = Field(default=None, description="Uses adaptive testing")


class RecommendResponse(BaseModel):
    """Response body for recommendation endpoint"""
    recommended_assessments: List[AssessmentRecommendation] = Field(
        ..., 
        description="List of recommended assessments (1-10)",
        min_length=1,
        max_length=10
    )
