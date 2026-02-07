"""Quiz API - next question, submit answer, metrics."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.middleware.auth import get_current_user_id
from app.middleware.rate_limit import rate_limit_dependency
from app.models.schemas import (
    AnswerRequest,
    AnswerResponse,
    MetricsResponse,
    NextQuestionResponse,
)
from app.services.metrics_service import MetricsService
from app.services.quiz_service import QuizService

router = APIRouter()


@router.get("/next", response_model=NextQuestionResponse)
async def get_next_question(
    user_id: Annotated[str, Depends(rate_limit_dependency)],
    quiz_service: Annotated[QuizService, Depends(QuizService)],
    session_id: str | None = Query(None),
):
    """Get next question. Creates new session if session_id omitted."""
    try:
        result = await quiz_service.get_next_question(user_id, session_id)
        return NextQuestionResponse(**result)
    except ValueError as e:
        if "No questions" in str(e):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(e),
            )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/answer", response_model=AnswerResponse)
async def submit_answer(
    body: AnswerRequest,
    user_id: Annotated[str, Depends(rate_limit_dependency)],
    quiz_service: Annotated[QuizService, Depends(QuizService)],
):
    """Submit answer. Idempotent via answer_idempotency_key."""
    try:
        result = await quiz_service.submit_answer(
            user_id=user_id,
            session_id=body.session_id,
            question_id=body.question_id,
            answer=body.answer,
            state_version=body.state_version,
            answer_idempotency_key=body.answer_idempotency_key,
        )
        return AnswerResponse(**result)
    except ValueError as e:
        if "State version mismatch" in str(e):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=str(e),
            )
        if "Question already answered" in str(e):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=str(e),
            )
        if "Question not found" in str(e):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(e),
            )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/metrics", response_model=MetricsResponse)
async def get_metrics(
    user_id: Annotated[str, Depends(rate_limit_dependency)],
    metrics_service: Annotated[MetricsService, Depends(MetricsService)],
):
    """Get user metrics (score, streak, accuracy, etc.)."""
    result = await metrics_service.get_metrics(user_id)
    return MetricsResponse(**result)
