from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Union
import librosa
import numpy as np
from app.config import settings


@dataclass
class AudioAnalysisMetrics:
    duration_sec: float
    active_speech_sec: float
    speech_to_silence_ratio: float
    rms_energy_mean: float
    rms_energy_std: float
    pitch_mean_hz: Optional[float]
    pitch_std_hz: Optional[float]
    voiced_ratio: float
    duration_ratio_vs_ref: Optional[float]


def load_audio_for_asr(audio_source: Union[str, Path]) -> np.ndarray:
    """Load an audio file as 16 kHz mono float32 waveform and trim leading/trailing silence."""
    waveform, _ = librosa.load(
        str(audio_source),
        sr=settings.TARGET_SAMPLE_RATE,
        mono=True,
    )
    if waveform.size > 0:
        trimmed, _ = librosa.effects.trim(waveform, top_db=25)
        if trimmed.size > 0:
            waveform = trimmed
    return waveform.astype(np.float32)


def analyze_audio_features(
    audio_source: Union[str, Path],
    reference_duration_sec: Optional[float] = None,
) -> AudioAnalysisMetrics:
    """Extract Librosa acoustic and fluency features from an audio file."""
    sr = settings.TARGET_SAMPLE_RATE
    y, _ = librosa.load(str(audio_source), sr=sr, mono=True)
    total_duration = float(len(y) / sr) if len(y) > 0 else 0.0

    if len(y) == 0:
        return AudioAnalysisMetrics(
            duration_sec=0.0,
            active_speech_sec=0.0,
            speech_to_silence_ratio=0.0,
            rms_energy_mean=0.0,
            rms_energy_std=0.0,
            pitch_mean_hz=None,
            pitch_std_hz=None,
            voiced_ratio=0.0,
            duration_ratio_vs_ref=None,
        )

    # Speech vs silence via energy thresholding
    intervals = librosa.effects.split(y, top_db=25, frame_length=2048, hop_length=512)
    active_samples = sum(int(end - start) for start, end in intervals)
    active_speech_sec = float(active_samples / sr)
    speech_to_silence_ratio = (
        round(min(active_speech_sec / total_duration, 1.0), 4)
        if total_duration > 0
        else 0.0
    )

    # RMS energy
    rms = librosa.feature.rms(y=y, frame_length=2048, hop_length=512)[0]
    rms_mean = float(np.mean(rms)) if rms.size > 0 else 0.0
    rms_std = float(np.std(rms)) if rms.size > 0 else 0.0

    # Pitch (F0) via YIN; report only when enough voiced frames are present
    y_trimmed, _ = librosa.effects.trim(y, top_db=25)
    pitch_mean_hz: Optional[float] = None
    pitch_std_hz: Optional[float] = None
    voiced_ratio = 0.0

    if len(y_trimmed) >= 2048:
        f0 = librosa.yin(
            y_trimmed,
            fmin=65.0,
            fmax=450.0,
            sr=sr,
            frame_length=2048,
            hop_length=512,
        )
        # Filter out boundary/unreliable extremes
        valid_f0 = f0[(f0 > 70.0) & (f0 < 430.0)]
        voiced_ratio = float(len(valid_f0) / len(f0)) if len(f0) > 0 else 0.0
        if voiced_ratio >= 0.15 and len(valid_f0) >= 5:
            pitch_mean_hz = round(float(np.median(valid_f0)), 2)
            pitch_std_hz = round(float(np.std(valid_f0)), 2)

    duration_ratio = (
        round(total_duration / reference_duration_sec, 4)
        if reference_duration_sec and reference_duration_sec > 0
        else None
    )

    return AudioAnalysisMetrics(
        duration_sec=round(total_duration, 2),
        active_speech_sec=round(active_speech_sec, 2),
        speech_to_silence_ratio=speech_to_silence_ratio,
        rms_energy_mean=round(rms_mean, 5),
        rms_energy_std=round(rms_std, 5),
        pitch_mean_hz=pitch_mean_hz,
        pitch_std_hz=pitch_std_hz,
        voiced_ratio=round(voiced_ratio, 4),
        duration_ratio_vs_ref=duration_ratio,
    )

