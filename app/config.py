import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "fallback-secret")

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", "sqlite:///hrbot.db"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    LLM_MODEL_NAME = os.getenv("LLM_MODEL_NAME")
    LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", 512))
    LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", 0.2))
    API_TOKEN = os.getenv("API_TOKEN", "dev-token")
    
    
