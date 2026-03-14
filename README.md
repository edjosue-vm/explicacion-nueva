# Vivid Explanations API

Motor de Explicaciones Adaptativas - A FastAPI-based backend for generating adaptive, interactive explanations using AI.

## Overview

This API provides intelligent, step-by-step explanations for any topic, adapting to different learning styles and allowing interactive exploration. It uses Google Gemini AI to generate content and Firebase for data persistence.

## Features

- **Adaptive Explanations**: Generate explanations in different styles (visual, analogy, technical, practical, simplified)
- **Interactive Learning**: Users can request more details, analogies, examples, or clarifications at any step
- **Progress Tracking**: Track user progress and interactions across sessions
- **AI-Powered**: Uses Google Gemini for intelligent content generation
- **Firebase Integration**: Persistent storage for explanations and user progress

## Architecture

```
backend/
├── app/
│   ├── main.py                 # FastAPI application entry point
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py         # Pydantic data models
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── explanations.py    # Explanation endpoints
│   │   └── interactions.py    # Interaction endpoints
│   └── services/
│       ├── __init__.py
│       ├── ai_service.py      # Gemini AI integration
│       └── firebase_service.py # Firebase operations
├── requirements.txt
└── .env.example
```

## Setup

### Prerequisites

- Python 3.9+
- Google Gemini API key
- Firebase project (optional, for data persistence)

### Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/edjosue-vm/explicacion-nueva.git
   cd explicacion-nueva/backend
   ```

2. **Create and activate a virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**:
   ```bash
   cp .env.example .env
   ```

   Edit `.env` and add your credentials:
   - `GEMINI_API_KEY`: Get from [Google AI Studio](https://makersuite.google.com/app/apikey)
   - Firebase credentials (optional, for persistence)

### Getting API Keys

#### Google Gemini API Key
1. Visit [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy the key and add it to your `.env` file

#### Firebase Setup (Optional)
1. Go to [Firebase Console](https://console.firebase.google.com/)
2. Create a new project or select existing
3. Go to Project Settings > Service Accounts
4. Click "Generate New Private Key"
5. Add credentials to `.env` file

## Running the Application

### Development Mode

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- **API**: http://localhost:8000
- **Interactive Docs**: http://localhost:8000/docs
- **Alternative Docs**: http://localhost:8000/redoc

### Production Mode

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

## API Endpoints

### Health Check

```bash
GET /
GET /health
```

### Explanations

#### Create a new explanation
```bash
POST /api/explanations/
Content-Type: application/json

{
  "topic": "How does photosynthesis work?",
  "user_id": "user123",
  "preferred_style": "visual",
  "context": "High school biology level"
}
```

**Response**: Full explanation with multiple steps

#### Get an existing explanation
```bash
GET /api/explanations/{explanation_id}
```

#### Get a specific step
```bash
GET /api/explanations/{explanation_id}/step/{step_number}
```

### Interactions

#### Handle user interaction
```bash
POST /api/interactions/
Content-Type: application/json

{
  "explanation_id": "uuid-here",
  "user_id": "user123",
  "interaction_type": "more_details",
  "current_step": 2,
  "user_input": "Can you explain this part more?"
}
```

**Interaction Types**:
- `continue`: Move to next step
- `back`: Move to previous step
- `more_details`: Get additional information
- `analogy`: Request an analogy
- `example`: Request a practical example
- `clarify`: Ask for clarification

#### Get user progress
```bash
GET /api/interactions/progress/{user_id}/{explanation_id}
```

## Data Models

### ExplanationStyle
- `visual`: Focus on visual descriptions and diagrams
- `analogy`: Use analogies and comparisons
- `technical`: Precise technical details
- `practical`: Real-world applications
- `simplified`: Easy-to-understand language

### ExplanationStep
- `step_number`: Step index
- `content`: Main explanation text
- `visual_type`: Type of visualization (diagram, animation, code, text, image)
- `visual_data`: Optional visual data or code examples
- `interaction_buttons`: Available interaction options
- `checkpoint`: Whether this is a comprehension checkpoint

## Example Usage

### Using cURL

```bash
# Create an explanation
curl -X POST "http://localhost:8000/api/explanations/" \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "What is recursion in programming?",
    "preferred_style": "simplified"
  }'

# Request more details on step 2
curl -X POST "http://localhost:8000/api/interactions/" \
  -H "Content-Type: application/json" \
  -d '{
    "explanation_id": "your-explanation-id",
    "interaction_type": "more_details",
    "current_step": 2
  }'
```

### Using Python

```python
import requests

# Create explanation
response = requests.post(
    "http://localhost:8000/api/explanations/",
    json={
        "topic": "How does machine learning work?",
        "preferred_style": "practical",
        "context": "I'm a software developer"
    }
)
explanation = response.json()
print(f"Created explanation: {explanation['id']}")

# Navigate to next step
interaction = requests.post(
    "http://localhost:8000/api/interactions/",
    json={
        "explanation_id": explanation["id"],
        "interaction_type": "continue",
        "current_step": 1
    }
)
print(interaction.json())
```

## Development

### Project Structure

- **models/schemas.py**: Pydantic models for request/response validation
- **routers/**: API endpoint definitions
  - `explanations.py`: CRUD operations for explanations
  - `interactions.py`: Handle user interactions
- **services/**: Business logic layer
  - `ai_service.py`: Gemini AI integration
  - `firebase_service.py`: Database operations

### Adding New Features

1. Define data models in `models/schemas.py`
2. Implement business logic in `services/`
3. Create API endpoints in `routers/`
4. Register routers in `main.py`

## Configuration

Environment variables (`.env`):

| Variable | Required | Description |
|----------|----------|-------------|
| `GEMINI_API_KEY` | Yes | Google Gemini API key |
| `FIREBASE_PROJECT_ID` | No | Firebase project ID |
| `FIREBASE_PRIVATE_KEY` | No | Firebase private key |
| `FIREBASE_CLIENT_EMAIL` | No | Firebase service account email |
| `API_HOST` | No | API host (default: 0.0.0.0) |
| `API_PORT` | No | API port (default: 8000) |
| `CORS_ORIGINS` | No | Allowed CORS origins (comma-separated) |
| `ENVIRONMENT` | No | Environment name (development/production) |

## Testing

Test the API using the interactive documentation:

1. Start the server
2. Open http://localhost:8000/docs
3. Try the endpoints with example data

## Troubleshooting

### Firebase not initialized
If you see "Firebase not initialized" warnings, either:
- Add Firebase credentials to `.env`
- Or continue without Firebase (explanations won't be persisted)

### Gemini API errors
- Verify your API key is correct
- Check you haven't exceeded rate limits
- Ensure you have billing enabled if required

### Import errors
Make sure you're running the app from the correct directory:
```bash
cd backend
uvicorn app.main:app --reload
```

## License

MIT License

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## Support

For issues and questions:
- Create an issue on GitHub
- Check the API documentation at `/docs`

---

Built with ❤️ using FastAPI and Google Gemini AI
