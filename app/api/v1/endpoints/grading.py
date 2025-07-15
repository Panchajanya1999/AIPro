# app/api/v1/endpoints/grading.py

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

# Import dependencies
from app.core.dependencies import get_llm_client, get_logger, get_system_config

# Import exceptions
from app.core.exceptions import LLMException

# Import schemas
from app.schemas.grading import (
    BatchGradeRequest,
    BatchGradeResponse,
    GradeResponseRequest,
    GradeResponseResponse,
    GradingCriteriaResponse,
    PerformanceCommentRequest,
    PerformanceCommentResponse,
)

# Import interview engine
from system.interview.interview_engine import InterviewEngine

# Create router
router = APIRouter(prefix="/grading", tags=["Grading"])


@router.post("/grade", response_model=GradeResponseResponse)
async def grade_response(
    request: GradeResponseRequest,
    logger: logging.Logger = Depends(get_logger),
    config=Depends(get_system_config),
):
    """
    Grade a single candidate response.

    Evaluates the response based on relevance, clarity, and alignment with job requirements.
    Returns a grade from 0-10 with optional feedback.
    """
    try:
        # Create temporary engine
        llm_client = get_llm_client()
        engine = InterviewEngine(llm_client, config, logger)

        # Combine all responses if follow-ups provided
        all_responses = request.candidate_response
        if request.follow_up_responses:
            all_responses += f"\n{request.follow_up_responses}"

        # Grade the response
        grade = engine.grade_response(
            request.question,
            request.candidate_response,
            all_responses,
            request.job_description,
            request.resume,
        )

        # Generate brief feedback based on grade
        if grade >= 8:
            feedback = "Excellent response demonstrating strong knowledge and communication skills."
            category = "excellent"
        elif grade >= 6:
            feedback = "Good response showing adequate understanding of the topic."
            category = "good"
        elif grade >= 4:
            feedback = "Average response with room for improvement in depth or clarity."
            category = "average"
        else:
            feedback = "Response needs significant improvement in relevance and detail."
            category = "poor"

        return GradeResponseResponse(
            grade=grade, max_grade=10, feedback=feedback, grade_category=category
        )

    except Exception as e:
        logger.error(f"Error grading response: {e}")
        raise LLMException(str(e)) from e


@router.post("/grade-batch", response_model=BatchGradeResponse)
async def grade_multiple_responses(
    request: BatchGradeRequest,
    logger: logging.Logger = Depends(get_logger),
    config=Depends(get_system_config),
):
    """
    Grade multiple candidate responses in batch.

    Useful for grading entire interview sessions or comparing multiple candidates.
    """
    try:
        # Create temporary engine
        llm_client = get_llm_client()
        engine = InterviewEngine(llm_client, config, logger)

        grades = []
        total_grade = 0

        for item in request.responses:
            question = item.get("question", "")
            response = item.get("response", "")

            if not question or not response:
                continue

            # Grade each response
            grade = engine.grade_response(
                question,
                response,
                response,  # No follow-ups in batch mode
                request.job_description,
                request.resume,
            )

            total_grade += grade

            # Create grade response
            grade_response = GradeResponseResponse(
                grade=grade,
                max_grade=10,
                feedback=None,
                grade_category="excellent"
                if grade >= 8
                else "good"
                if grade >= 6
                else "average"
                if grade >= 4
                else "poor",
            )
            grades.append(grade_response)

        average_grade = total_grade / len(grades) if grades else 0

        return BatchGradeResponse(
            grades=grades,
            average_grade=round(average_grade, 2),
            total_responses=len(grades),
        )

    except Exception as e:
        logger.error(f"Error in batch grading: {e}")
        raise LLMException(str(e)) from e


@router.get("/criteria", response_model=GradingCriteriaResponse)
async def get_grading_criteria():
    """
    Get the grading criteria used for evaluating responses.

    This helps understand how responses are evaluated.
    """
    return GradingCriteriaResponse(
        criteria={
            "relevance": "How well the response addresses the question and job requirements",
            "technical_accuracy": "Correctness of technical concepts and terminology",
            "clarity": "Clear communication and structure of the response",
            "depth": "Level of detail and thoroughness in the answer",
            "experience": "Demonstration of relevant practical experience",
            "problem_solving": "Evidence of analytical and problem-solving skills",
        },
        weights={
            "relevance": 0.25,
            "technical_accuracy": 0.20,
            "clarity": 0.15,
            "depth": 0.15,
            "experience": 0.15,
            "problem_solving": 0.10,
        },
    )


@router.post("/performance-comment", response_model=PerformanceCommentResponse)
async def generate_performance_comment(
    request: PerformanceCommentRequest,
    logger: logging.Logger = Depends(get_logger),
    config=Depends(get_system_config),
):
    """
    Generate overall performance comment for a candidate.

    Analyzes all responses and grades to provide comprehensive feedback
    including strengths, areas for improvement, and hiring recommendation.
    """
    try:
        # Create temporary engine
        llm_client = get_llm_client()
        engine = InterviewEngine(llm_client, config, logger)

        # Calculate average grade
        average_grade = engine.calculate_average_grade(request.grades)

        # Generate overall comment
        comment = engine.generate_overall_comment(
            request.question_response_pairs,
            request.grades,
            request.job_description,
            request.resume,
        )

        # Extract strengths and improvements from grades
        strengths = []
        improvements = []

        for _i, (qr_pair, grade) in enumerate(
            zip(request.question_response_pairs, request.grades)
        ):
            if grade >= 8:
                strengths.append(
                    f"Strong response to: {qr_pair.get('question', '')[:50]}..."
                )
            elif grade < 5:
                improvements.append(
                    f"Improve response to: {qr_pair.get('question', '')[:50]}..."
                )

        # If no specific strengths/improvements, add general ones
        if not strengths:
            if average_grade >= 7:
                strengths = [
                    "Overall solid technical knowledge",
                    "Good communication skills",
                ]
            elif average_grade >= 5:
                strengths = ["Shows potential", "Basic understanding of concepts"]

        if not improvements:
            if average_grade < 7:
                improvements = [
                    "Provide more specific examples",
                    "Deeper technical knowledge needed",
                ]
            elif average_grade < 5:
                improvements = ["Significant skill gap", "More preparation needed"]

        # Determine recommendation
        if average_grade >= 8:
            recommendation = "Strongly recommend for next round"
        elif average_grade >= 6:
            recommendation = "Recommend for next round"
        elif average_grade >= 4:
            recommendation = "Consider for next round with reservations"
        else:
            recommendation = "Do not recommend for next round"

        return PerformanceCommentResponse(
            overall_comment=comment,
            average_grade=average_grade,
            strengths=strengths[:3],  # Limit to top 3
            areas_for_improvement=improvements[:3],  # Limit to top 3
            recommendation=recommendation,
        )

    except Exception as e:
        logger.error(f"Error generating performance comment: {e}")
        raise LLMException(str(e)) from e


@router.post("/compare-responses")
async def compare_candidate_responses(
    responses: list[dict[str, str]],
    logger: logging.Logger = Depends(get_logger),
    config=Depends(get_system_config),
):
    """
    Compare multiple candidate responses to the same question.

    Useful for comparative analysis in hiring decisions.
    """
    try:
        if len(responses) < 2:
            raise HTTPException(
                status_code=400, detail="At least 2 responses required for comparison"
            )

        # Create temporary engine
        llm_client = get_llm_client()
        engine = InterviewEngine(llm_client, config, logger)

        # Grade each response
        comparison_results = []

        for resp in responses:
            candidate_id = resp.get("candidate_id", "Unknown")
            question = resp.get("question", "")
            response = resp.get("response", "")
            jd = resp.get("job_description", "")
            resume = resp.get("resume", "")

            grade = engine.grade_response(question, response, response, jd, resume)

            comparison_results.append(
                {
                    "candidate_id": candidate_id,
                    "grade": grade,
                    "response_preview": response[:200] + "..."
                    if len(response) > 200
                    else response,
                }
            )

        # Sort by grade
        comparison_results.sort(key=lambda x: x["grade"], reverse=True)

        return {
            "question": responses[0].get("question", ""),
            "comparisons": comparison_results,
            "best_response": comparison_results[0]["candidate_id"],
            "ranking": [r["candidate_id"] for r in comparison_results],
        }

    except Exception as e:
        logger.error(f"Error comparing responses: {e}")
        raise
