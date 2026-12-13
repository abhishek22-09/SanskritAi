from fastapi import APIRouter, HTTPException
from app.database import get_db_connection
from app.models import ShlokaOut

router = APIRouter(prefix="/api/shlokas", tags=["shlokas"])


@router.get("", response_model=list[ShlokaOut])
def list_shlokas():
    with get_db_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, title, sanskrit_text, transliteration, meaning, difficulty, reference_audio_path
            FROM shlokas
            ORDER BY id
            """
        ).fetchall()
        return [ShlokaOut(**dict(row)) for row in rows]


@router.get("/{shloka_id}", response_model=ShlokaOut)
def get_shloka(shloka_id: int):
    with get_db_connection() as conn:
        row = conn.execute(
            """
            SELECT id, title, sanskrit_text, transliteration, meaning, difficulty, reference_audio_path
            FROM shlokas
            WHERE id = ?
            """,
            (shloka_id,),
        ).fetchone()
        if row is None:
            raise HTTPException(
                status_code=404, detail=f"Shloka with id {shloka_id} not found."
            )
        return ShlokaOut(**dict(row))
