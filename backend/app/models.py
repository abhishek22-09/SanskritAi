from typing import Any, Optional
from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    model_id: str
    model_loaded: bool
    device: str


class ShlokaOut(BaseModel):
    id: int
    title: str
    sanskrit_text: str
    transliteration: str
    meaning: str
    difficulty: str
    reference_audio_path: Optional[str] = None


class AlignmentOp(BaseModel):
    op: str
    ref: str
    pred: str


class ErrorItem(BaseModel):
    type: str
    expected: str
    heard: str
    message: str


class AnalyzeResponse(BaseModel):
    attempt_id: int
    shloka_id: int
    shloka_title: str
    recognized_text: str
    reference_text: str
    text_similarity_score: float
    audio_fluency_score: float
    overall_score: float
    character_error_rate: float
    akshara_error_rate: float
    akshara_alignment: list[AlignmentOp]
    errors: list[ErrorItem]
    audio_metrics: dict[str, Any]
    feedback: list[str]
    created_at: str


class AttemptSummary(BaseModel):
    attempt_id: int
    shloka_id: int
    shloka_title: str
    recognized_text: str
    overall_score: float
    text_similarity_score: float
    audio_fluency_score: float
    character_error_rate: float
    akshara_error_rate: float
    created_at: str


class AttemptDetail(AnalyzeResponse):
    audio_path: str
