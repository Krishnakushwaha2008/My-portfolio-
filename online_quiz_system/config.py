"""
config.py
------------------------------------------------------------
Central configuration for the Online Quiz & Examination System.

The database is now Google Cloud Firestore, accessed through the
Firebase Admin SDK. Instead of a MySQL host/user/password, we only
need the path to a Firebase service-account JSON key file.

All values can be overridden using environment variables so that
you never have to hard-code secrets into the code. If you prefer,
create a `.env` file in this same folder and put the variables
there (python-dotenv will load them automatically).
------------------------------------------------------------
"""

import os

# Load variables from a .env file if it exists (optional convenience).
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # python-dotenv is optional; the app still works without it.
    pass


class Config:
    """Application-wide settings."""

    # ---- Flask ----
    # SECRET_KEY is used to sign session cookies. Change it in production!
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-secret-key-in-production")

    # ---- Firebase / Firestore ----
    # Path to the service-account key JSON you download from the
    # Firebase console (Project settings -> Service accounts ->
    # "Generate new private key"). Keep this file OUT of git.
    FIREBASE_CREDENTIALS = os.environ.get(
        "FIREBASE_CREDENTIALS", "serviceAccountKey.json"
    )

    # Optional: only needed if you use Realtime Database features.
    # For pure Firestore you can leave this unset.
    FIREBASE_PROJECT_ID = os.environ.get("FIREBASE_PROJECT_ID", "")
