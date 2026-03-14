from fastapi import APIRouter, HTTPException, status
from datetime import datetime
import uuid

from app.models.schemas import (
    InteractionRequest,
    InteractionResponse,
    InteractionType,
    ExplanationStep,
    UserProgress
)
from app.services.ai_service import generate_interaction_response
from app.services.firebase_service import (
    get_explanation,
    save_user_progress,
    get_user_progress,
    update_explanation
)

router = APIRouter()


@router.post("/", response_model=InteractionResponse)
async def handle_interaction(request: InteractionRequest):
    """
    Handle user interaction with an explanation step.

    This endpoint processes user interactions like requesting more details,
    analogies, examples, or clarifications, and generates appropriate responses.
    """
    try:
        # Retrieve the explanation
        explanation = await get_explanation(request.explanation_id)

        if not explanation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Explanation {request.explanation_id} not found"
            )

        # Validate the current step
        total_steps = explanation.get("total_steps", 0)
        if request.current_step < 1 or request.current_step > total_steps:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid step number. Must be between 1 and {total_steps}"
            )

        # Get the current step
        steps = explanation.get("steps", [])
        current_step = steps[request.current_step - 1]

        # Process the interaction based on type
        interaction_result = await process_interaction(
            interaction_type=request.interaction_type,
            explanation=explanation,
            current_step=current_step,
            step_number=request.current_step,
            user_input=request.user_input
        )

        # Update user progress if user_id is provided
        if request.user_id:
            await update_user_progress(
                user_id=request.user_id,
                explanation_id=request.explanation_id,
                current_step=request.current_step,
                interaction_type=request.interaction_type,
                interaction_data={
                    "timestamp": datetime.utcnow().isoformat(),
                    "type": request.interaction_type,
                    "user_input": request.user_input
                }
            )

        return interaction_result

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing interaction: {str(e)}"
        )


async def process_interaction(
    interaction_type: InteractionType,
    explanation: dict,
    current_step: dict,
    step_number: int,
    user_input: str = None
) -> InteractionResponse:
    """
    Process different types of user interactions.
    """
    if interaction_type == InteractionType.CONTINUE:
        # Move to next step
        total_steps = explanation.get("total_steps", 0)
        if step_number < total_steps:
            next_step = explanation["steps"][step_number]
            return InteractionResponse(
                success=True,
                next_step=ExplanationStep(**next_step),
                branched=False,
                message="Moving to next step"
            )
        else:
            return InteractionResponse(
                success=True,
                next_step=None,
                branched=False,
                message="You've completed all steps!"
            )

    elif interaction_type == InteractionType.BACK:
        # Move to previous step
        if step_number > 1:
            prev_step = explanation["steps"][step_number - 2]
            return InteractionResponse(
                success=True,
                next_step=ExplanationStep(**prev_step),
                branched=False,
                message="Moving to previous step"
            )
        else:
            return InteractionResponse(
                success=False,
                next_step=None,
                branched=False,
                message="Already at the first step"
            )

    elif interaction_type in [
        InteractionType.MORE_DETAILS,
        InteractionType.ANALOGY,
        InteractionType.EXAMPLE,
        InteractionType.CLARIFY
    ]:
        # Generate additional content using AI
        additional_content = await generate_interaction_response(
            topic=explanation.get("topic"),
            current_content=current_step.get("content"),
            interaction_type=interaction_type,
            user_input=user_input,
            style=explanation.get("style")
        )

        return InteractionResponse(
            success=True,
            next_step=additional_content,
            branched=True,
            message=f"Generated {interaction_type.value} for current step"
        )

    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown interaction type: {interaction_type}"
        )


@router.get("/progress/{user_id}/{explanation_id}", response_model=UserProgress)
async def get_progress(user_id: str, explanation_id: str):
    """
    Get user's progress for a specific explanation.
    """
    try:
        progress = await get_user_progress(user_id, explanation_id)

        if not progress:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No progress found for user {user_id} on explanation {explanation_id}"
            )

        return UserProgress(**progress)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving progress: {str(e)}"
        )


async def update_user_progress(
    user_id: str,
    explanation_id: str,
    current_step: int,
    interaction_type: InteractionType,
    interaction_data: dict
):
    """
    Update user's progress in the database.
    """
    try:
        # Get existing progress or create new
        progress = await get_user_progress(user_id, explanation_id)

        if progress:
            # Update existing progress
            progress["current_step"] = current_step
            if current_step not in progress["completed_steps"]:
                progress["completed_steps"].append(current_step)
            progress["interactions"].append(interaction_data)
            progress["updated_at"] = datetime.utcnow().isoformat()
        else:
            # Create new progress record
            progress = {
                "user_id": user_id,
                "explanation_id": explanation_id,
                "current_step": current_step,
                "completed_steps": [current_step],
                "interactions": [interaction_data],
                "understanding_score": 0.0,
                "created_at": datetime.utcnow().isoformat(),
                "updated_at": datetime.utcnow().isoformat()
            }

        # Save to database
        await save_user_progress(user_id, explanation_id, progress)

    except Exception as e:
        # Log error but don't fail the request
        print(f"Error updating user progress: {str(e)}")
