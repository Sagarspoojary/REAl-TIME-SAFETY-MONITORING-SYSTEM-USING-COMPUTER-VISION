"""
SentinelAI - Firebase Admin Authentication Module (Phase 3)
Verifies client-side Firebase ID Tokens using Firebase Admin SDK.
"""

import os
import logging
from typing import Dict, Any
from dotenv import load_dotenv
import firebase_admin
from firebase_admin import credentials, auth

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("sentinel.auth")

load_dotenv()

FIREBASE_CREDENTIALS_PATH = os.getenv("FIREBASE_CREDENTIALS_PATH", "firebase-service-account.json")

# Initialize Firebase Admin SDK safely
_firebase_initialized = False

if not firebase_admin._apps:
    if os.path.exists(FIREBASE_CREDENTIALS_PATH):
        try:
            cred = credentials.Certificate(FIREBASE_CREDENTIALS_PATH)
            firebase_admin.initialize_app(cred)
            _firebase_initialized = True
            logger.info(f"Firebase Admin SDK initialized with certificate: {FIREBASE_CREDENTIALS_PATH}")
        except Exception as e:
            logger.error(f"Failed to initialize Firebase Admin SDK from '{FIREBASE_CREDENTIALS_PATH}': {e}")
    else:
        logger.warning(
            f"Notice: Firebase service account file '{FIREBASE_CREDENTIALS_PATH}' not found. "
            "Firebase Admin SDK is in uninitialized state. Add the service account JSON for live token verification."
        )
else:
    _firebase_initialized = True


def verify_firebase_token(id_token: str) -> Dict[str, Any]:
    """
    Verifies a Firebase ID token sent from the client-side Firebase Modular SDK.
    Returns decoded user payload:
      {
        "uid": str,
        "email": str,
        "name": str,
        "provider": str
      }
    Raises ValueError on invalid/expired tokens or uninitialized SDK.
    """
    if not id_token or not id_token.strip():
        raise ValueError("Firebase ID token must not be empty.")

    if not _firebase_initialized and not firebase_admin._apps:
        raise ValueError(
            "Firebase Admin SDK is not initialized. Please configure FIREBASE_CREDENTIALS_PATH in .env."
        )

    try:
        decoded_token = auth.verify_id_token(id_token)
        uid = decoded_token.get("uid")
        email = decoded_token.get("email", "")
        name = decoded_token.get("name") or email.split("@")[0] or "Security Operator"

        # Determine sign-in provider (e.g., google.com, password, etc.)
        firebase_identities = decoded_token.get("firebase", {})
        sign_in_provider = firebase_identities.get("sign_in_provider", "local")
        if "google" in sign_in_provider.lower():
            provider = "google"
        elif "password" in sign_in_provider.lower():
            provider = "password"
        else:
            provider = sign_in_provider

        return {
            "uid": uid,
            "email": email,
            "name": name,
            "provider": provider,
        }
    except Exception as e:
        logger.warning(f"Firebase ID token verification failed: {e}")
        raise ValueError(f"Invalid or expired Firebase ID token: {e}")
