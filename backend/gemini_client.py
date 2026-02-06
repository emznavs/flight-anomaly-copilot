import os
from pathlib import Path
from dotenv import load_dotenv

# Ensure we load backend/.env even when running from repo root.
load_dotenv(dotenv_path=Path(__file__).resolve().parent / ".env")
API_KEY = os.getenv("GEMINI_API_KEY")

# If google-genai provides a client:
try:
    from google import genai
    client = genai.Client(api_key=API_KEY)
except Exception as e:
    # fallback to requests if SDK not available
    client = None
