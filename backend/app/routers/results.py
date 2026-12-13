import json
from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.config import settings
from app.database import get_db_connection
from app.models import AttemptDetail, AttemptSummary

router = APIRouter(prefix="/api/results", tags=["results"])

AUDIO_MIME_TYPES = {
    ".wav": "audio/wav",
    ".ogg": "audio/ogg",
    ".flac": "audio/flac",
    ".mp3": "audio/mpeg",
    ".webm": "audio/webm",
    ".m4a": "audio/mp4",
}


@router.get("", response_model=list[AttemptSummary])
def list_results(limit: int = 50):
    safe_limit = max(1, min(limit, 200))
    with get_db_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                a.id AS attempt_id,
                a.shloka_id,
                s.title AS shloka_title,
                a.recognized_text,
                a.overall_score,
                a.text_accuracy_score AS text_similarity_score,
                a.fluency_score AS audio_fluency_score,
                a.character_error_rate,
                a.akshara_error_rate,
                a.created_at
            FROM attempts a
            JOIN shlokas s ON s.id = a.shloka_id
            ORDER BY a.created_at DESC, a.id DESC
            LIMIT ?
            """,
            (safe_limit,),
        ).fetchall()

    return [
        AttemptSummary(
            attempt_id=row["attempt_id"],
            shloka_id=row["shloka_id"],
            shloka_title=row["shloka_title"],
            recognized_text=row["recognized_text"],
            overall_score=row["overall_score"],
            text_similarity_score=row["text_similarity_score"],
            audio_fluency_score=row["audio_fluency_score"],
            character_error_rate=row["character_error_rate"],
            akshara_error_rate=row["akshara_error_rate"],
            created_at=str(row["created_at"]),
        )
        for row in rows
    ]


@router.get("/{attempt_id}", response_model=AttemptDetail)
def get_result_detail(attempt_id: int):
    with get_db_connection() as conn:
        row = conn.execute(
            """
            SELECT
                a.id AS attempt_id,
                a.shloka_id,
                s.title AS shloka_title,
                s.sanskrit_text AS reference_text,
                a.audio_path,
                a.recognized_text,
                a.overall_score,
                a.text_accuracy_score AS text_similarity_score,
                a.fluency_score AS audio_fluency_score,
                a.character_error_rate,
                a.akshara_error_rate,
                a.errors_json,
                a.feedback_json,
                a.audio_metrics_json,
                a.alignment_json,
                a.created_at
            FROM attempts a
            JOIN shlokas s ON s.id = a.shloka_id
            WHERE a.id = ?
            """,
            (attempt_id,),
        ).fetchone()

    if row is None:
        raise HTTPException(
            status_code=404, detail=f"Attempt with id {attempt_id} not found."
        )

    return AttemptDetail(
        attempt_id=row["attempt_id"],
        shloka_id=row["shloka_id"],
        shloka_title=row["shloka_title"],
        reference_text=row["reference_text"],
        audio_path=row["audio_path"],
        recognized_text=row["recognized_text"],
        overall_score=row["overall_score"],
        text_similarity_score=row["text_similarity_score"],
        audio_fluency_score=row["audio_fluency_score"],
        character_error_rate=row["character_error_rate"],
        akshara_error_rate=row["akshara_error_rate"],
        akshara_alignment=json.loads(row["alignment_json"]),
        errors=json.loads(row["errors_json"]),
        audio_metrics=json.loads(row["audio_metrics_json"]),
        feedback=json.loads(row["feedback_json"]),
        created_at=str(row["created_at"]),
    )


@router.get("/{attempt_id}/audio")
def get_attempt_audio(attempt_id: int):
    with get_db_connection() as conn:
        row = conn.execute(
            "SELECT audio_path FROM attempts WHERE id = ?",
            (attempt_id,),
        ).fetchone()

    if row is None or not row["audio_path"]:
        raise HTTPException(
            status_code=404, detail=f"Recording for attempt {attempt_id} not found."
        )

    # Restrict strictly to filename inside RECORDINGS_DIR to prevent path traversal
    safe_filename = Path(row["audio_path"]).name
    recordings_root = settings.RECORDINGS_DIR.resolve()
    target_path = (recordings_root / safe_filename).resolve()

    if target_path.parent != recordings_root or not target_path.is_file():
        raise HTTPException(
            status_code=404, detail="Recorded audio file is no longer available."
        )

    media_type = AUDIO_MIME_TYPES.get(
        target_path.suffix.lower(), "application/octet-stream"
    )
    return FileResponse(
        path=str(target_path),
        media_type=media_type,
        filename=safe_filename,
    )
