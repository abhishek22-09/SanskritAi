from pathlib import Path
from typing import Union
import numpy as np
import torch
from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor

from app.config import settings
from app.services.audio_processor import load_audio_for_asr


class SanskritASRService:
    """Singleton service for local PyTorch Sanskrit ASR inference."""

    def __init__(self) -> None:
        self.model_id: str = settings.ASR_MODEL_ID
        self.device: torch.device = torch.device(
            "cuda" if torch.cuda.is_available() else "cpu"
        )
        self.processor: Wav2Vec2Processor | None = None
        self.model: Wav2Vec2ForCTC | None = None

    @property
    def is_loaded(self) -> bool:
        return self.processor is not None and self.model is not None

    def load_model(self) -> None:
        """Load processor and model once into memory."""
        if self.is_loaded:
            return

        self.processor = Wav2Vec2Processor.from_pretrained(self.model_id)
        self.model = Wav2Vec2ForCTC.from_pretrained(self.model_id)
        self.model.to(self.device)
        self.model.eval()

    def transcribe_waveform(self, waveform: np.ndarray) -> str:
        """Transcribe a 16 kHz mono float32 waveform to Devanagari text."""
        if not self.is_loaded:
            self.load_model()

        assert self.processor is not None
        assert self.model is not None

        if waveform.size == 0:
            return ""

        inputs = self.processor(
            waveform,
            sampling_rate=settings.TARGET_SAMPLE_RATE,
            return_tensors="pt",
            padding=True,
        )
        input_values = inputs.input_values.to(self.device)
        attention_mask = (
            inputs.attention_mask.to(self.device)
            if "attention_mask" in inputs
            else None
        )

        with torch.no_grad():
            logits = self.model(
                input_values,
                attention_mask=attention_mask,
            ).logits

        predicted_ids = torch.argmax(logits, dim=-1)
        transcription = self.processor.batch_decode(
            predicted_ids, skip_special_tokens=True
        )[0]
        transcription = transcription.replace("<s>", "").replace("</s>", "")
        return " ".join(transcription.split())

    def transcribe_file(self, audio_path: Union[str, Path]) -> str:
        """Load an audio file with Librosa and return Sanskrit transcription."""
        waveform = load_audio_for_asr(audio_path)
        return self.transcribe_waveform(waveform)


asr_service = SanskritASRService()
