import json
import uuid
from pathlib import Path
from typing import Optional

import librosa
from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.config import settings
from app.database import get_db_connection
from app.models import AnalyzeResponse
from app.services.asr_service import asr_service
from app.services.audio_processor import analyze_audio_features, load_audio_for_asr
from app.services.evaluator import evaluate_pronunciation

router = APIRouter(prefix="/api/analyze", tags=["analyze"])

ALLOWED_EXTENSIONS = {".wav", ".ogg", ".flac", ".mp3", ".webm", ".m4a"}
MAX_AUDIO_BYTES = 25 * 1024 * 1024  # 25 MB


def _resolve_reference_duration(reference_audio_path: Optional[str]) -> Optional[float]:
    if not reference_audio_path:
        return None
    filename = Path(reference_audio_path).name
    local_path = settings.REFERENCE_AUDIO_DIR / filename
    if not local_path.exists():
        return None
    try:
        return float(librosa.get_duration(path=str(local_path)))
    except Exception:
        return None


@router.post("", response_model=AnalyzeResponse)
async def analyze_recitation(
    shloka_id: int = Form(...),
    audio: UploadFile = File(...),
):
    # 1. Validate shloka exists
    with get_db_connection() as conn:
        shloka = conn.execute(
            "SELECT id, title, sanskrit_text, reference_audio_path FROM shlokas WHERE id = ?",
            (shloka_id,),
        ).fetchone()

    if shloka is None:
        raise HTTPException(
            status_code=404, detail=f"Shloka with id {shloka_id} not found."
        )

    # 2. Validate uploaded file metadata and size
    if not audio.filename:
        raise HTTPException(status_code=400, detail="Audio filename is missing.")

    ext = Path(audio.filename).suffix.lower() or ".wav"
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported audio format. Allowed formats: WAV, OGG, FLAC, MP3, WEBM, M4A.",
        )

    content = await audio.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded audio file is empty.")
    if len(content) > MAX_AUDIO_BYTES:
        raise HTTPException(
            status_code=400, detail="Audio file exceeds maximum allowed size of 25 MB."
        )

    # 3. Persist recording temporarily/permanently
    saved_filename = f"{uuid.uuid4().hex}{ext}"
    saved_path = settings.RECORDINGS_DIR / saved_filename
    saved_path.write_bytes(content)

    # 4. Load and preprocess audio + run ASR
    try:
        waveform = load_audio_for_asr(saved_path)
        if waveform.size == 0:
            raise ValueError("Decoded waveform is empty.")
        ref_duration = _resolve_reference_duration(shloka["reference_audio_path"])
        audio_metrics = analyze_audio_features(
            saved_path, reference_duration_sec=ref_duration
        )
        recognized_text = asr_service.transcribe_waveform(waveform)
    except HTTPException:
        saved_path.unlink(missing_ok=True)
        raise
    except Exception:
        saved_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=400,
            detail="Unable to decode audio file. The file may be corrupted or use an unsupported codec.",
        )

    # 5. Evaluate pronunciation
    evaluation = evaluate_pronunciation(
        reference_text=shloka["sanskrit_text"],
        predicted_text=recognized_text,
        audio_metrics=audio_metrics,
    )

    # 6. Save attempt in SQLite
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO attempts (
                shloka_id,
                audio_path,
                recognized_text,
                overall_score,
                text_accuracy_score,
                fluency_score,
                character_error_rate,
                akshara_error_rate,
                errors_json,
                feedback_json,
                audio_metrics_json,
                alignment_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                shloka_id,
                str(saved_filename),
                recognized_text,
                evaluation.overall_score,
                evaluation.text_similarity_score,
                evaluation.audio_fluency_score,
                evaluation.character_error_rate,
                evaluation.akshara_error_rate,
                json.dumps(evaluation.errors, ensure_ascii=False),
                json.dumps(evaluation.feedback, ensure_ascii=False),
                json.dumps(evaluation.audio_metrics, ensure_ascii=False),
                json.dumps(evaluation.akshara_alignment, ensure_ascii=False),
            ),
        )
        attempt_id = cursor.lastrowid
        row = cursor.execute(
            "SELECT created_at FROM attempts WHERE id = ?", (attempt_id,)
        ).fetchone()
        created_at = str(row["created_at"]) if row else ""

    return AnalyzeResponse(
        attempt_id=attempt_id,
        shloka_id=shloka_id,
        shloka_title=shloka["title"],
        recognized_text=recognized_text,
        reference_text=shloka["sanskrit_text"],
        text_similarity_score=evaluation.text_similarity_score,
        audio_fluency_score=evaluation.audio_fluency_score,
        overall_score=evaluation.overall_score,
        character_error_rate=evaluation.character_error_rate,
        akshara_error_rate=evaluation.akshara_error_rate,
        akshara_alignment=evaluation.akshara_alignment,
        errors=evaluation.errors,
        audio_metrics=evaluation.audio_metrics,
        feedback=evaluation.feedback,
        created_at=created_at,
    )
