import argparse
import sys
from pathlib import Path

from app.services.asr_service import asr_service


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Standalone Sanskrit ASR test script using Harveenchadha/vakyansh-wav2vec2-sanskrit-sam-60"
    )
    parser.add_argument(
        "audio_path",
        type=Path,
        help="Path to a WAV audio file",
    )
    args = parser.parse_args()

    if not args.audio_path.exists():
        print(f"Error: Audio file not found: {args.audio_path}", file=sys.stderr)
        return 1

    print(f"Loading model: {asr_service.model_id}")
    print(f"Using device: {asr_service.device}")
    asr_service.load_model()

    transcription = asr_service.transcribe_file(args.audio_path)
    print(f"Transcription: {transcription}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
