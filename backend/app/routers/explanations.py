from fastapi import APIRouter, HTTPException, status
from typing import Optional
import uuid
from datetime import datetime

from app.models.schemas import (
    ExplanationRequest,
    ExplanationResponse,
    ExplanationStep,
    ExplanationStyle,
    InteractionButton,
    InteractionType
)
from app.services.ai_service import generate_explanation
from app.services.firebase_service import save_explanation, get_explanation

router = APIRouter()


@router.post("/", response_model=ExplanationResponse, status_code=status.HTTP_201_CREATED)
async def create_explanation(request: ExplanationRequest):
    """
    Create a new adaptive explanation for the given topic.

    This endpoint generates a step-by-step explanation using AI,
    adapting to the user's preferred learning style.
    """
    try:
        # Generate unique explanation ID
        explanation_id = str(uuid.uuid4())

        # Determine the style to use (default to simplified if not specified)
        style = request.preferred_style or ExplanationStyle.SIMPLIFIED

        # Generate the explanation using AI service
        steps = await generate_explanation(
            topic=request.topic,
            style=style,
            context=request.context,
            user_id=request.user_id
        )

        # Create the response
        response = ExplanationResponse(
            id=explanation_id,
            topic=request.topic,
            current_step=1,
            total_steps=len(steps),
            steps=steps,
            style=style,
            metadata={
                "created_at": datetime.utcnow().isoformat(),
                "user_id": request.user_id,
                "context": request.context
            }
        )

        # Save to Firebase
        await save_explanation(explanation_id, response.model_dump())

        return response

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating explanation: {str(e)}"
        )


@router.get("/{explanation_id}", response_model=ExplanationResponse)
async def get_explanation_by_id(explanation_id: str):
    """
    Retrieve an existing explanation by its ID.
    """
    try:
        explanation = await get_explanation(explanation_id)

        if not explanation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Explanation {explanation_id} not found"
            )

        return ExplanationResponse(**explanation)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving explanation: {str(e)}"
        )


@router.get("/{explanation_id}/step/{step_number}", response_model=ExplanationStep)
async def get_explanation_step(explanation_id: str, step_number: int):
    """
    Retrieve a specific step from an explanation.
    """
    try:
        explanation = await get_explanation(explanation_id)

        if not explanation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Explanation {explanation_id} not found"
            )

        steps = explanation.get("steps", [])

        if step_number < 1 or step_number > len(steps):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid step number. Must be between 1 and {len(steps)}"
            )

        return ExplanationStep(**steps[step_number - 1])

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving step: {str(e)}"
        )
