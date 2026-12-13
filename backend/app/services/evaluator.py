import re
import unicodedata
from dataclasses import dataclass, asdict
from typing import Any

from app.services.audio_processor import AudioAnalysisMetrics

# Devanagari akshara (orthographic syllable) pattern
_AKSHARA_RE = re.compile(
    r"(?:[क-हक़-य़]्)*[क-हक़-य़](?:[ा-ौृ-ॣ])?(?:[ँंः]|्)?"
    r"|[अ-औऋॠऌॡॐ][ँंः]?"
    r"|[\u0900-\u097F]"
)

_PUNCT_AND_SPACE_RE = re.compile(r"[।॥,.;:!?\"'\-—()\s]+")

_VOWEL_SIGNS = set("ािीुूृॄेैोौअआइईउऊऋएऐओऔ")
_CONSONANT_RANGE = ("\u0915", "\u0939")


def normalize_sanskrit_text(text: str, remove_spaces: bool = False) -> str:
    """
    Normalize Devanagari text for fair Sanskrit ASR comparison:
    - Unicode NFC normalization
    - Strip punctuation and normalize whitespace
    - Map equivalent representations: ॐ -> ओम, ऽ -> '', ं -> म्
    - Retain only Devanagari characters (U+0900..U+097F) and spaces
    """
    if not text:
        return ""

    norm = unicodedata.normalize("NFC", text)
    norm = norm.replace("ॐ", "ओम")
    norm = norm.replace("ऽ", "")
    # Anusvara (ं) is frequently transcribed as explicit म् by CTC ASR
    norm = norm.replace("ं", "म्")

    # Replace punctuation with spaces, then keep only Devanagari + space
    norm = _PUNCT_AND_SPACE_RE.sub(" ", norm)
    filtered = "".join(
        ch for ch in norm if ("\u0900" <= ch <= "\u097F") or ch == " "
    )
    collapsed = " ".join(filtered.split())
    if remove_spaces:
        return collapsed.replace(" ", "")
    return collapsed


def segment_aksharas(text: str) -> list[str]:
    """Segment normalized Devanagari text (without spaces) into aksharas."""
    clean = normalize_sanskrit_text(text, remove_spaces=True)
    if not clean:
        return []
    return _AKSHARA_RE.findall(clean)


def align_sequences(ref_seq: list[str] | str, pred_seq: list[str] | str) -> tuple[int, list[dict[str, str]]]:
    """
    Compute Levenshtein edit distance and backtrace alignment operations.
    Each operation is {'op': 'equal'|'replace'|'delete'|'insert', 'ref': str, 'pred': str}.
    """
    m, n = len(ref_seq), len(pred_seq)
    dp = [[0] * (n + 1) for _ in range(m + 1)]

    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j

    for i in range(1, m + 1):
        for j in range(1, n + 1):
            cost = 0 if ref_seq[i - 1] == pred_seq[j - 1] else 1
            dp[i][j] = min(
                dp[i - 1][j] + 1,      # delete
                dp[i][j - 1] + 1,      # insert
                dp[i - 1][j - 1] + cost,  # equal / replace
            )

    # Backtrace
    ops: list[dict[str, str]] = []
    i, j = m, n
    while i > 0 or j > 0:
        if i > 0 and j > 0:
            cost = 0 if ref_seq[i - 1] == pred_seq[j - 1] else 1
            if dp[i][j] == dp[i - 1][j - 1] + cost:
                ops.append(
                    {
                        "op": "equal" if cost == 0 else "replace",
                        "ref": ref_seq[i - 1],
                        "pred": pred_seq[j - 1],
                    }
                )
                i -= 1
                j -= 1
                continue
        if i > 0 and dp[i][j] == dp[i - 1][j] + 1:
            ops.append({"op": "delete", "ref": ref_seq[i - 1], "pred": ""})
            i -= 1
        else:
            ops.append({"op": "insert", "ref": "", "pred": pred_seq[j - 1]})
            j -= 1

    ops.reverse()
    return dp[m][n], ops


def _compute_audio_fluency_score(metrics: AudioAnalysisMetrics) -> float:
    """
    Compute a transparent 0-100 audio fluency score from Librosa metrics:
    - Speech-to-silence ratio (40%): ideal 0.55 - 0.92
    - Energy presence & stability (25%): non-silent RMS with steady delivery
    - Pacing / duration ratio vs reference (35%): ideal 0.75 - 1.35 (or neutral 80 if no ref)
    """
    if metrics.duration_sec <= 0.1 or metrics.rms_energy_mean <= 0.0:
        return 0.0

    # 1. Speech-to-silence score (0-100)
    ssr = metrics.speech_to_silence_ratio
    if 0.55 <= ssr <= 0.92:
        ssr_score = 100.0
    elif ssr < 0.55:
        ssr_score = max(0.0, (ssr / 0.55) * 100.0)
    else:
        ssr_score = max(60.0, 100.0 - (ssr - 0.92) * 200.0)

    # 2. Energy consistency score (0-100)
    cv = metrics.rms_energy_std / max(metrics.rms_energy_mean, 1e-6)
    if metrics.rms_energy_mean < 0.003:
        energy_score = 40.0
    elif cv <= 1.2:
        energy_score = 100.0
    else:
        energy_score = max(50.0, 100.0 - (cv - 1.2) * 35.0)

    # 3. Pacing score (0-100)
    if metrics.duration_ratio_vs_ref is not None:
        ratio = metrics.duration_ratio_vs_ref
        if 0.75 <= ratio <= 1.35:
            pacing_score = 100.0
        elif ratio < 0.75:
            pacing_score = max(30.0, (ratio / 0.75) * 100.0)
        else:
            pacing_score = max(30.0, 100.0 - (ratio - 1.35) * 80.0)
    else:
        pacing_score = 80.0

    fluency = 0.40 * ssr_score + 0.25 * energy_score + 0.35 * pacing_score
    return round(max(0.0, min(100.0, fluency)), 1)


def _build_feedback(
    akshara_ops: list[dict[str, str]],
    char_ops: list[dict[str, str]],
    metrics: AudioAnalysisMetrics,
    text_score: float,
) -> tuple[list[dict[str, str]], list[str]]:
    """Extract structured error items and actionable feedback from actual alignment diffs."""
    errors: list[dict[str, str]] = []
    feedback: list[str] = []

    substitutions = [op for op in akshara_ops if op["op"] == "replace"]
    deletions = [op for op in akshara_ops if op["op"] == "delete"]
    insertions = [op for op in akshara_ops if op["op"] == "insert"]

    for op in substitutions[:8]:
        errors.append(
            {
                "type": "substitution",
                "expected": op["ref"],
                "heard": op["pred"],
                "message": f"Expected syllable '{op['ref']}', heard '{op['pred']}'.",
            }
        )
    for op in deletions[:5]:
        errors.append(
            {
                "type": "deletion",
                "expected": op["ref"],
                "heard": "",
                "message": f"Syllable '{op['ref']}' was missed or unclear.",
            }
        )
    for op in insertions[:5]:
        errors.append(
            {
                "type": "insertion",
                "expected": "",
                "heard": op["pred"],
                "message": f"Extra syllable '{op['pred']}' detected.",
            }
        )

    # Pattern-based actionable feedback grounded in actual char/akshara diffs
    dropped_visarga = any(
        op["op"] == "delete" and op["ref"] == "ः" for op in char_ops
    )
    if dropped_visarga:
        feedback.append(
            "Visarga (ः) endings were dropped in the transcription—articulate the soft breath release at visarga syllables."
        )

    vowel_shifts = sum(
        1
        for op in char_ops
        if op["op"] == "replace"
        and (op["ref"] in _VOWEL_SIGNS or op["pred"] in _VOWEL_SIGNS)
    )
    if vowel_shifts >= 2:
        feedback.append(
            f"Detected {vowel_shifts} vowel/mātrā differences; pay attention to clear vowel articulation."
        )

    if substitutions:
        sample_pairs = ", ".join(
            f"'{op['ref']}' → '{op['pred']}'" for op in substitutions[:3]
        )
        feedback.append(f"Review syllable clarity around: {sample_pairs}.")

    if deletions:
        missed = ", ".join(f"'{op['ref']}'" for op in deletions[:4])
        feedback.append(f"Some syllables were missed or indistinct: {missed}.")

    # Audio fluency feedback
    if metrics.speech_to_silence_ratio < 0.50:
        feedback.append(
            f"Speech-to-silence ratio is low ({metrics.speech_to_silence_ratio:.0%}); reduce long pauses between words."
        )
    if metrics.duration_ratio_vs_ref is not None:
        if metrics.duration_ratio_vs_ref < 0.75:
            feedback.append(
                f"Recitation was noticeably faster than the reference ({metrics.duration_ratio_vs_ref:.2f}x duration); slow down for clearer syllables."
            )
        elif metrics.duration_ratio_vs_ref > 1.35:
            feedback.append(
                f"Recitation was noticeably slower than the reference ({metrics.duration_ratio_vs_ref:.2f}x duration); aim for steadier pacing."
            )

    if text_score >= 85.0 and not feedback:
        feedback.append(
            "Strong overall recitation—syllables and pacing align closely with the reference."
        )
    elif not feedback:
        feedback.append(
            "Practice reciting the shloka slowly phrase by phrase, then compare again."
        )

    feedback.append(
        "Note: Scores are approximate estimates from ASR text alignment and acoustic fluency; subtle phonetic features (aspiration, exact vowel length, retroflexion) are not directly measured."
    )

    return errors, feedback


@dataclass
class EvaluationResult:
    normalized_reference: str
    normalized_predicted: str
    character_error_rate: float
    akshara_error_rate: float
    text_similarity_score: float
    audio_fluency_score: float
    overall_score: float
    akshara_alignment: list[dict[str, str]]
    errors: list[dict[str, str]]
    feedback: list[str]
    audio_metrics: dict[str, Any]


def evaluate_pronunciation(
    reference_text: str,
    predicted_text: str,
    audio_metrics: AudioAnalysisMetrics,
) -> EvaluationResult:
    """Compare recognized Sanskrit text and Librosa audio metrics against reference shloka."""
    norm_ref = normalize_sanskrit_text(reference_text, remove_spaces=True)
    norm_pred = normalize_sanskrit_text(predicted_text, remove_spaces=True)

    ref_aksharas = segment_aksharas(reference_text)
    pred_aksharas = segment_aksharas(predicted_text)

    char_dist, char_ops = align_sequences(norm_ref, norm_pred)
    akshara_dist, akshara_ops = align_sequences(ref_aksharas, pred_aksharas)

    char_denom = max(len(norm_ref), len(norm_pred), 1)
    akshara_denom = max(len(ref_aksharas), len(pred_aksharas), 1)

    cer = round(char_dist / max(len(norm_ref), 1), 4)
    aer = round(akshara_dist / max(len(ref_aksharas), 1), 4)

    char_sim = max(0.0, 1.0 - (char_dist / char_denom))
    akshara_sim = max(0.0, 1.0 - (akshara_dist / akshara_denom))

    # Weighted text similarity: 60% akshara-level + 40% character-level
    text_similarity_score = round((0.60 * akshara_sim + 0.40 * char_sim) * 100.0, 1)
    audio_fluency_score = _compute_audio_fluency_score(audio_metrics)

    # Overall approximate score: 70% text similarity + 30% audio fluency
    overall_score = round(
        0.70 * text_similarity_score + 0.30 * audio_fluency_score, 1
    )

    errors, feedback = _build_feedback(
        akshara_ops=akshara_ops,
        char_ops=char_ops,
        metrics=audio_metrics,
        text_score=text_similarity_score,
    )

    return EvaluationResult(
        normalized_reference=norm_ref,
        normalized_predicted=norm_pred,
        character_error_rate=cer,
        akshara_error_rate=aer,
        text_similarity_score=text_similarity_score,
        audio_fluency_score=audio_fluency_score,
        overall_score=overall_score,
        akshara_alignment=akshara_ops,
        errors=errors,
        feedback=feedback,
        audio_metrics=asdict(audio_metrics),
    )
