# app/schemas/grading.py

from typing import List, Optional, Dict
from pydantic import BaseModel, Field, validator

class GradeResponseRequest(BaseModel):
    """Request model for grading a response"""
    question: str = Field(..., description="The interview question")
    candidate_response: str = Field(..., description="Candidate's response")
    follow_up_responses: Optional[str] = Field(None, description="Combined follow-up responses")
    job_description: str = Field(..., description="Job description for context")
    resume: str = Field(..., description="Resume for context")
    
    @validator("candidate_response")
    def validate_response(cls, v):
        if len(v.strip()) < 10:
            raise ValueError("Response too short for meaningful grading")
        return v

class GradeResponseResponse(BaseModel):
    """Response model for grading"""
    grade: int = Field(..., ge=0, le=10, description="Grade from 0-10")
    max_grade: int = Field(10, description="Maximum possible grade")
    feedback: Optional[str] = Field(None, description="Brief feedback on the grade")
    grade_category: str = Field(..., description="Category: excellent/good/average/poor")
    
    @validator("grade_category", pre=True, always=True)
    def set_grade_category(cls, v, values):
        grade = values.get("grade", 0)
        if grade >= 8:
            return "excellent"
        elif grade >= 6:
            return "good"
        elif grade >= 4:
            return "average"
        else:
            return "poor"

class BatchGradeRequest(BaseModel):
    """Request to grade multiple responses"""
    responses: List[Dict[str, str]] = Field(
        ..., 
        description="List of {question, response} pairs"
    )
    job_description: str
    resume: str

class BatchGradeResponse(BaseModel):
    """Response for batch grading"""
    grades: List[GradeResponseResponse]
    average_grade: float
    total_responses: int

class GradingCriteriaResponse(BaseModel):
    """Response showing grading criteria used"""
    criteria: Dict[str, str] = Field(
        ...,
        description="Grading criteria categories and descriptions"
    )
    weights: Dict[str, float] = Field(
        ...,
        description="Weight of each criterion"
    )

class PerformanceCommentRequest(BaseModel):
    """Request to generate overall performance comment"""
    question_response_pairs: List[Dict[str, any]] = Field(
        ...,
        description="List of Q&A pairs with grades"
    )
    grades: List[int] = Field(..., description="List of grades")
    job_description: str
    resume: str

class PerformanceCommentResponse(BaseModel):
    """Response with performance comment"""
    overall_comment: str
    average_grade: float
    strengths: List[str] = Field(default_factory=list)
    areas_for_improvement: List[str] = Field(default_factory=list)
    recommendation: str = Field(..., description="hiring recommendation")
    
    @validator("recommendation", pre=True, always=True)
    def set_recommendation(cls, v, values):
        avg = values.get("average_grade", 0)
        if avg >= 8:
            return "Strongly recommend for next round"
        elif avg >= 6:
            return "Recommend for next round"
        elif avg >= 4:
            return "Consider for next round with reservations"
        else:
            return "Do not recommend for next round"
