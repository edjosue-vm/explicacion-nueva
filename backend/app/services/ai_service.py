import google.generativeai as genai
import os
from typing import List, Optional
import json

from app.models.schemas import (
    ExplanationStep,
    ExplanationStyle,
    InteractionButton,
    InteractionType
)

# Initialize Gemini API
genai.configure(api_key=os.getenv("GEMINI_API_KEY", ""))

# Model configuration
MODEL_NAME = "gemini-pro"


def get_style_prompt(style: ExplanationStyle) -> str:
    """
    Get the appropriate prompt instructions for each explanation style.
    """
    style_prompts = {
        ExplanationStyle.VISUAL: "Focus on visual descriptions, diagrams, and spatial relationships. Use vivid imagery and visual metaphors.",
        ExplanationStyle.ANALOGY: "Use analogies and comparisons to familiar concepts. Connect new ideas to everyday experiences.",
        ExplanationStyle.TECHNICAL: "Provide precise technical details, terminology, and formal explanations. Be accurate and comprehensive.",
        ExplanationStyle.PRACTICAL: "Focus on practical applications and real-world use cases. Show how to apply the concepts.",
        ExplanationStyle.SIMPLIFIED: "Break down complex ideas into simple, easy-to-understand language. Avoid jargon and use clear examples."
    }
    return style_prompts.get(style, style_prompts[ExplanationStyle.SIMPLIFIED])


def create_interaction_buttons(step_number: int, total_steps: int) -> List[InteractionButton]:
    """
    Create standard interaction buttons for a step.
    """
    buttons = [
        InteractionButton(
            type=InteractionType.MORE_DETAILS,
            label="More Details",
            icon="📖",
            description="Get additional information about this step"
        ),
        InteractionButton(
            type=InteractionType.ANALOGY,
            label="Show Analogy",
            icon="🔗",
            description="See a relatable analogy"
        ),
        InteractionButton(
            type=InteractionType.EXAMPLE,
            label="See Example",
            icon="💡",
            description="View a practical example"
        ),
        InteractionButton(
            type=InteractionType.CLARIFY,
            label="Clarify",
            icon="❓",
            description="Ask for clarification"
        )
    ]

    # Add navigation buttons
    if step_number > 1:
        buttons.append(
            InteractionButton(
                type=InteractionType.BACK,
                label="Previous",
                icon="⬅️",
                description="Go to previous step"
            )
        )

    if step_number < total_steps:
        buttons.append(
            InteractionButton(
                type=InteractionType.CONTINUE,
                label="Continue",
                icon="➡️",
                description="Move to next step"
            )
        )

    return buttons


async def generate_explanation(
    topic: str,
    style: ExplanationStyle,
    context: Optional[str] = None,
    user_id: Optional[str] = None
) -> List[ExplanationStep]:
    """
    Generate a step-by-step explanation using Google Gemini AI.

    Args:
        topic: The topic to explain
        style: The preferred explanation style
        context: Additional context about the user's background or needs
        user_id: Optional user identifier for personalization

    Returns:
        List of ExplanationStep objects
    """
    try:
        # Build the prompt
        style_instruction = get_style_prompt(style)
        context_str = f"\n\nAdditional context: {context}" if context else ""

        prompt = f"""You are an adaptive explanation engine. Generate a step-by-step explanation for the following topic.

Topic: {topic}

Style: {style.value}
Style Instructions: {style_instruction}{context_str}

Generate a structured explanation with 4-6 steps. For each step, provide:
1. Clear, concise content (2-3 sentences)
2. The type of visual that would be most helpful (diagram, animation, code, text, image)
3. Any relevant visual data or code examples

Format your response as a JSON array of steps with this structure:
[
  {{
    "step_number": 1,
    "content": "explanation text",
    "visual_type": "diagram|animation|code|text|image",
    "visual_data": {{"type": "flowchart", "nodes": [], "edges": []}} or {{"code": "example code", "language": "python"}} or null,
    "checkpoint": false
  }},
  ...
]

Make step 3 or 4 a checkpoint (checkpoint: true) where understanding should be verified.

Respond ONLY with the JSON array, no additional text.
"""

        # Call Gemini API
        model = genai.GenerativeModel(MODEL_NAME)
        response = model.generate_content(prompt)

        # Parse the response
        response_text = response.text.strip()

        # Remove markdown code blocks if present
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]

        response_text = response_text.strip()

        # Parse JSON
        steps_data = json.loads(response_text)

        # Convert to ExplanationStep objects
        steps = []
        total_steps = len(steps_data)

        for step_data in steps_data:
            interaction_buttons = create_interaction_buttons(
                step_data["step_number"],
                total_steps
            )

            step = ExplanationStep(
                step_number=step_data["step_number"],
                content=step_data["content"],
                visual_type=step_data["visual_type"],
                visual_data=step_data.get("visual_data"),
                interaction_buttons=interaction_buttons,
                checkpoint=step_data.get("checkpoint", False)
            )
            steps.append(step)

        return steps

    except Exception as e:
        # Fallback to a basic explanation if AI fails
        print(f"Error generating AI explanation: {str(e)}")
        return get_fallback_explanation(topic, style)


def get_fallback_explanation(topic: str, style: ExplanationStyle) -> List[ExplanationStep]:
    """
    Provide a fallback explanation when AI generation fails.
    """
    steps = [
        ExplanationStep(
            step_number=1,
            content=f"Welcome! Let's explore {topic} together. This is an introduction to the topic.",
            visual_type="text",
            visual_data=None,
            interaction_buttons=create_interaction_buttons(1, 3),
            checkpoint=False
        ),
        ExplanationStep(
            step_number=2,
            content=f"Here are the key concepts related to {topic}. Understanding these fundamentals is important.",
            visual_type="diagram",
            visual_data={"type": "concept_map", "central": topic},
            interaction_buttons=create_interaction_buttons(2, 3),
            checkpoint=True
        ),
        ExplanationStep(
            step_number=3,
            content=f"Now you understand the basics of {topic}! You can explore more or practice with examples.",
            visual_type="text",
            visual_data=None,
            interaction_buttons=create_interaction_buttons(3, 3),
            checkpoint=False
        )
    ]
    return steps


async def generate_interaction_response(
    topic: str,
    current_content: str,
    interaction_type: InteractionType,
    user_input: Optional[str] = None,
    style: Optional[ExplanationStyle] = None
) -> ExplanationStep:
    """
    Generate additional content based on user interaction.

    Args:
        topic: The main topic being explained
        current_content: The content of the current step
        interaction_type: Type of interaction requested
        user_input: Optional user input for clarification requests
        style: Preferred explanation style

    Returns:
        New ExplanationStep with additional content
    """
    try:
        # Build interaction-specific prompt
        interaction_prompts = {
            InteractionType.MORE_DETAILS: "Provide more detailed information and deeper insights about this concept.",
            InteractionType.ANALOGY: "Create a clear, relatable analogy to help understand this concept better.",
            InteractionType.EXAMPLE: "Provide a concrete, practical example that demonstrates this concept.",
            InteractionType.CLARIFY: f"Clarify and address this specific question: {user_input or 'Can you explain this differently?'}"
        }

        interaction_instruction = interaction_prompts.get(
            interaction_type,
            "Provide additional helpful information."
        )

        prompt = f"""You are helping a user understand a topic better.

Topic: {topic}
Current explanation: {current_content}
User request: {interaction_instruction}

Generate a helpful response as a JSON object with this structure:
{{
  "step_number": 0,
  "content": "your detailed response here",
  "visual_type": "diagram|animation|code|text|image",
  "visual_data": {{relevant visual data}} or null,
  "checkpoint": false
}}

Respond ONLY with the JSON object, no additional text.
"""

        # Call Gemini API
        model = genai.GenerativeModel(MODEL_NAME)
        response = model.generate_content(prompt)

        # Parse response
        response_text = response.text.strip()

        # Remove markdown code blocks if present
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]

        response_text = response_text.strip()

        # Parse JSON
        step_data = json.loads(response_text)

        # Create ExplanationStep
        step = ExplanationStep(
            step_number=step_data["step_number"],
            content=step_data["content"],
            visual_type=step_data["visual_type"],
            visual_data=step_data.get("visual_data"),
            interaction_buttons=create_interaction_buttons(0, 1),
            checkpoint=False
        )

        return step

    except Exception as e:
        print(f"Error generating interaction response: {str(e)}")
        # Fallback response
        return ExplanationStep(
            step_number=0,
            content=f"Here's more information about {topic}: {current_content}",
            visual_type="text",
            visual_data=None,
            interaction_buttons=create_interaction_buttons(0, 1),
            checkpoint=False
        )
