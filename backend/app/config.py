from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "AI-Powered Sanskrit Shloka Pronunciation Analyzer"
    VERSION: str = "0.1.0"

    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    REFERENCE_AUDIO_DIR: Path = DATA_DIR / "reference_audio"
    RECORDINGS_DIR: Path = DATA_DIR / "recordings"
    DB_PATH: Path = DATA_DIR / "app.db"

    ASR_MODEL_ID: str = "Harveenchadha/vakyansh-wav2vec2-sanskrit-sam-60"
    TARGET_SAMPLE_RATE: int = 16000

    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


settings = Settings()

# Ensure required data directories exist
settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
settings.REFERENCE_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
settings.RECORDINGS_DIR.mkdir(parents=True, exist_ok=True)
