"""
SentinelAI - Firebase Admin Authentication Module
Verifies client-side Firebase ID Tokens using Firebase Admin SDK.
"""

import logging
from typing import Any, Dict

import firebase_admin
from firebase_admin import auth, credentials

from .config import FIREBASE_CREDENTIALS_PATH

logger = logging.getLogger("sentinel.auth")

_firebase_initialized = False

if not firebase_admin._apps:
    if FIREBASE_CREDENTIALS_PATH.exists():
        try:
            cred = credentials.Certificate(str(FIREBASE_CREDENTIALS_PATH))
            firebase_admin.initialize_app(cred)
            _firebase_initialized = True
            logger.info("Firebase Admin SDK initialized: %s", FIREBASE_CREDENTIALS_PATH)
        except Exception as exc:
            logger.error(
                "Failed to initialize Firebase Admin SDK from '%s': %s",
                FIREBASE_CREDENTIALS_PATH,
                exc,
            )
    else:
        logger.warning(
            "Firebase service account file '%s' not found. "
            "Add it to the project root for live token verification.",
            FIREBASE_CREDENTIALS_PATH,
        )
else:
    _firebase_initialized = True


def is_firebase_ready() -> bool:
    return _firebase_initialized or bool(firebase_admin._apps)


def verify_firebase_token(id_token: str) -> Dict[str, Any]:
    """
    Verify a Firebase ID token sent from the React frontend.
    Returns { uid, email, name, provider } or raises ValueError.
    """
    if not id_token or not id_token.strip():
        raise ValueError("Firebase ID token must not be empty.")

    if not is_firebase_ready():
        raise ValueError(
            "Firebase Admin SDK is not initialized. Check FIREBASE_CREDENTIALS_PATH in .env."
        )

    try:
        decoded = auth.verify_id_token(id_token)
        uid = decoded.get("uid")
        email = decoded.get("email", "")
        name = decoded.get("name") or (email.split("@")[0] if email else "Security Operator")

        sign_in_provider = (
            decoded.get("firebase", {}).get("sign_in_provider", "firebase")
        )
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
    except Exception as exc:
        logger.warning("Firebase ID token verification failed: %s", exc)
        raise ValueError(f"Invalid or expired Firebase ID token: {exc}") from exc
