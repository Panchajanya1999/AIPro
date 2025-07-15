# app/schemas/questions.py

from typing import Optional

from pydantic import BaseModel, Field, field_validator


class QuestionGenerationRequest(BaseModel):
    """Request model for generating interview questions"""

    job_description: str = Field(..., min_length=50, description="Job description text")
    resume: str = Field(..., min_length=100, description="Resume content")
    num_questions: int = Field(
        5, ge=1, le=20, description="Number of questions to generate"
    )

    @field_validator("job_description", "resume")
    @classmethod
    def validate_content_length(cls, v, info):
        field_name = info.field_name
        max_length = 50000 if field_name == "job_description" else 100000
        if len(v) > max_length:
            raise ValueError(f"{field_name} too long (max {max_length} characters)")
        return v


class QuestionGenerationResponse(BaseModel):
    """Response model for generated questions"""

    questions: list[str]
    num_questions: int
    job_title: Optional[str] = None
    source: str = Field(
        default="generated", description="Source of questions (generated/database)"
    )


class FollowUpQuestionRequest(BaseModel):
    """Request model for generating follow-up questions"""

    original_question: str = Field(..., description="The original interview question")
    candidate_response: str = Field(
        ..., description="Candidate's response to the question"
    )
    job_description: str = Field(..., description="Job description for context")
    resume: str = Field(..., description="Resume for context")


class FollowUpQuestionResponse(BaseModel):
    """Response model for follow-up question"""

    follow_up_question: str
    context_used: bool = Field(True, description="Whether JD/resume context was used")


class QuestionBankRequest(BaseModel):
    """Request to add questions to the bank"""

    job_title: str = Field(..., description="Job title/role")
    questions: list[str] = Field(..., min_items=1, description="Questions to add")
    category: str = Field("general", description="Question category")


class QuestionBankResponse(BaseModel):
    """Response for question bank operations"""

    questions_added: int
    job_title: str
    category: str
    status: str


class QuestionSearchRequest(BaseModel):
    """Request to search questions from bank"""

    job_title: str = Field(..., description="Job title to search for")
    limit: int = Field(10, ge=1, le=50, description="Maximum questions to return")


class QuestionSearchResponse(BaseModel):
    """Response for question search"""

    questions: list[str]
    job_title: str
    total_found: int
    source: str = "question_bank"


class QuestionValidationRequest(BaseModel):
    """Request to validate if text is a valid question"""

    text: str = Field(..., description="Text to validate as question")


class QuestionValidationResponse(BaseModel):
    """Response for question validation"""

    is_valid: bool
    reason: Optional[str] = None
    question_type: Optional[str] = None  # e.g., "open-ended", "technical", "behavioral"
