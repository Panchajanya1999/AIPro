# app/schemas/grading.py

from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator, model_validator


class GradeResponseRequest(BaseModel):
    """Request model for grading a response"""
    question: str = Field(..., description="The interview question")
    candidate_response: str = Field(..., description="Candidate's response")
    follow_up_responses: Optional[str] = Field(None, description="Combined follow-up responses")
    job_description: str = Field(..., description="Job description for context")
    resume: str = Field(..., description="Resume for context")

    @field_validator("candidate_response")
    @classmethod
    def validate_response(cls, v):
        if len(v.strip()) < 10:
            raise ValueError("Response too short for meaningful grading")
        return v

class GradeResponseResponse(BaseModel):
    """Response model for grading"""
    grade: int = Field(..., ge=0, le=10, description="Grade from 0-10")
    max_grade: int = Field(10, description="Maximum possible grade")
    feedback: Optional[str] = Field(None, description="Brief feedback on the grade")
    grade_category: Optional[str] = Field(None, description="Category: excellent/good/average/poor")

    @model_validator(mode='after')
    def set_grade_category(self):
        if self.grade >= 8:
            self.grade_category = "excellent"
        elif self.grade >= 6:
            self.grade_category = "good"
        elif self.grade >= 4:
            self.grade_category = "average"
        else:
            self.grade_category = "poor"
        return self

class BatchGradeRequest(BaseModel):
    """Request to grade multiple responses"""
    responses: list[dict[str, str]] = Field(
        ...,
        description="List of {question, response} pairs"
    )
    job_description: str
    resume: str

class BatchGradeResponse(BaseModel):
    """Response for batch grading"""
    grades: list[GradeResponseResponse]
    average_grade: float
    total_responses: int

class GradingCriteriaResponse(BaseModel):
    """Response showing grading criteria used"""
    criteria: dict[str, str] = Field(
        ...,
        description="Grading criteria categories and descriptions"
    )
    weights: dict[str, float] = Field(
        ...,
        description="Weight of each criterion"
    )

class PerformanceCommentRequest(BaseModel):
    """Request to generate overall performance comment"""
    question_response_pairs: list[dict[str, Any]] = Field(
        ...,
        description="List of Q&A pairs with grades"
    )
    grades: list[int] = Field(..., description="List of grades")
    job_description: str
    resume: str

class PerformanceCommentResponse(BaseModel):
    """Response with performance comment"""
    overall_comment: str
    average_grade: float
    strengths: list[str] = Field(default_factory=list)
    areas_for_improvement: list[str] = Field(default_factory=list)
    recommendation: Optional[str] = Field(None, description="hiring recommendation")

    @model_validator(mode='after')
    def set_recommendation(self):
        if self.average_grade >= 8:
            self.recommendation = "Strongly recommend for next round"
        elif self.average_grade >= 6:
            self.recommendation = "Recommend for next round"
        elif self.average_grade >= 4:
            self.recommendation = "Consider for next round with reservations"
        else:
            self.recommendation = "Do not recommend for next round"
        return self
