"""
config.py
------------------------------------------------------------
Central configuration for the Online Quiz & Examination System.

All values can be overridden using environment variables so that
you never have to hard-code your real MySQL password into the code.
If you prefer, create a `.env` file in this same folder and put the
variables there (python-dotenv will load them automatically).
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

    # ---- MySQL database connection ----
    # Update these to match your local MySQL server.
    MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")   # <-- put your MySQL password here
    MYSQL_DB = os.environ.get("MYSQL_DB", "online_quiz_system")
    MYSQL_PORT = int(os.environ.get("MYSQL_PORT", 3306))
