import firebase_admin
from firebase_admin import credentials, firestore
import os
import json
from typing import Optional, Dict, Any

# Global Firestore client
db = None


def initialize_firebase():
    """
    Initialize Firebase Admin SDK.

    This function sets up the Firebase connection using credentials
    from environment variables. It should be called once at app startup.
    """
    global db

    try:
        # Check if already initialized
        if firebase_admin._apps:
            print("Firebase already initialized")
            db = firestore.client()
            return

        # Get Firebase credentials from environment
        project_id = os.getenv("FIREBASE_PROJECT_ID")
        private_key = os.getenv("FIREBASE_PRIVATE_KEY")
        client_email = os.getenv("FIREBASE_CLIENT_EMAIL")

        # Check if credentials are provided
        if not all([project_id, private_key, client_email]):
            print("Warning: Firebase credentials not found in environment variables")
            print("Firebase integration will be disabled")
            return

        # Replace escaped newlines in private key
        if private_key:
            private_key = private_key.replace('\\n', '\n')

        # Create credentials dict
        cred_dict = {
            "type": "service_account",
            "project_id": project_id,
            "private_key": private_key,
            "client_email": client_email,
            "token_uri": "https://oauth2.googleapis.com/token"
        }

        # Initialize Firebase
        cred = credentials.Certificate(cred_dict)
        firebase_admin.initialize_app(cred)

        # Get Firestore client
        db = firestore.client()

        print(f"Firebase initialized successfully for project: {project_id}")

    except Exception as e:
        print(f"Error initializing Firebase: {str(e)}")
        print("Firebase integration will be disabled")


async def save_explanation(explanation_id: str, explanation_data: dict) -> bool:
    """
    Save an explanation to Firestore.

    Args:
        explanation_id: Unique identifier for the explanation
        explanation_data: Dictionary containing explanation data

    Returns:
        True if successful, False otherwise
    """
    if not db:
        print("Warning: Firebase not initialized, skipping save")
        return False

    try:
        doc_ref = db.collection("explanations").document(explanation_id)
        doc_ref.set(explanation_data)
        return True
    except Exception as e:
        print(f"Error saving explanation: {str(e)}")
        return False


async def get_explanation(explanation_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieve an explanation from Firestore.

    Args:
        explanation_id: Unique identifier for the explanation

    Returns:
        Dictionary containing explanation data, or None if not found
    """
    if not db:
        print("Warning: Firebase not initialized")
        return None

    try:
        doc_ref = db.collection("explanations").document(explanation_id)
        doc = doc_ref.get()

        if doc.exists:
            return doc.to_dict()
        return None
    except Exception as e:
        print(f"Error retrieving explanation: {str(e)}")
        return None


async def update_explanation(explanation_id: str, update_data: dict) -> bool:
    """
    Update an existing explanation in Firestore.

    Args:
        explanation_id: Unique identifier for the explanation
        update_data: Dictionary containing fields to update

    Returns:
        True if successful, False otherwise
    """
    if not db:
        print("Warning: Firebase not initialized, skipping update")
        return False

    try:
        doc_ref = db.collection("explanations").document(explanation_id)
        doc_ref.update(update_data)
        return True
    except Exception as e:
        print(f"Error updating explanation: {str(e)}")
        return False


async def save_user_progress(user_id: str, explanation_id: str, progress_data: dict) -> bool:
    """
    Save user's progress for an explanation.

    Args:
        user_id: User identifier
        explanation_id: Explanation identifier
        progress_data: Dictionary containing progress data

    Returns:
        True if successful, False otherwise
    """
    if not db:
        print("Warning: Firebase not initialized, skipping save")
        return False

    try:
        # Use composite key for document ID
        doc_id = f"{user_id}_{explanation_id}"
        doc_ref = db.collection("user_progress").document(doc_id)
        doc_ref.set(progress_data)
        return True
    except Exception as e:
        print(f"Error saving user progress: {str(e)}")
        return False


async def get_user_progress(user_id: str, explanation_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieve user's progress for an explanation.

    Args:
        user_id: User identifier
        explanation_id: Explanation identifier

    Returns:
        Dictionary containing progress data, or None if not found
    """
    if not db:
        print("Warning: Firebase not initialized")
        return None

    try:
        doc_id = f"{user_id}_{explanation_id}"
        doc_ref = db.collection("user_progress").document(doc_id)
        doc = doc_ref.get()

        if doc.exists:
            return doc.to_dict()
        return None
    except Exception as e:
        print(f"Error retrieving user progress: {str(e)}")
        return None


async def get_user_all_progress(user_id: str) -> list:
    """
    Retrieve all progress records for a user.

    Args:
        user_id: User identifier

    Returns:
        List of progress dictionaries
    """
    if not db:
        print("Warning: Firebase not initialized")
        return []

    try:
        progress_ref = db.collection("user_progress")
        query = progress_ref.where("user_id", "==", user_id)
        docs = query.stream()

        progress_list = []
        for doc in docs:
            progress_list.append(doc.to_dict())

        return progress_list
    except Exception as e:
        print(f"Error retrieving user progress: {str(e)}")
        return []
