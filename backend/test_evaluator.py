from pathlib import Path
from app.services.asr_service import asr_service
from app.services.audio_processor import analyze_audio_features
from app.services.evaluator import evaluate_pronunciation

TEST_CASES = [
    (
        "Gayatri Mantra",
        Path("data/reference_audio/gayatri_mantra.wav"),
        "ॐ भूर्भुवः स्वः तत्सवितुर्वरेण्यं भर्गो देवस्य धीमहि धियो यो नः प्रचोदयात्",
        20.86,
    ),
    (
        "Mahamrityunjaya Mantra",
        Path("data/test_audio/mrityunjaya.wav"),
        "ॐ त्र्यम्बकं यजामहे सुगन्धिं पुष्टिवर्धनम् उर्वारुकमिव बन्धनान्मृत्योर्मुक्षीय माऽमृतात्",
        17.18,
    ),
    (
        "Adhama Dhanamichanti",
        Path("data/test_audio/adhama_shloka.wav"),
        "अधमा धनमिच्छन्ति धनं मानं च मध्यमाः उत्तमा मानमिच्छन्ति मानो हि महतां धनम्",
        13.20,
    ),
    (
        "Abhayam Sarvabhutebhyah",
        Path("data/test_audio/abhayam_shloka.wav"),
        "अभयं सर्वभूतेभ्यो दत्त्वा यश्चरते मुनिः तस्यापि सर्वभूतेभ्यो न भयं विद्यते क्वचित्",
        14.00,
    ),
]


def main() -> None:
    asr_service.load_model()
    for title, path, ref_text, ref_dur in TEST_CASES:
        pred_text = asr_service.transcribe_file(path)
        metrics = analyze_audio_features(path, reference_duration_sec=ref_dur)
        result = evaluate_pronunciation(ref_text, pred_text, metrics)

        print(f"\n==================== {title} ====================")
        print(f"Normalized REF : {result.normalized_reference}")
        print(f"Normalized PRED: {result.normalized_predicted}")
        print(
            f"CER: {result.character_error_rate:.2%} | "
            f"AER: {result.akshara_error_rate:.2%}"
        )
        print(
            f"Scores -> Text: {result.text_similarity_score} | "
            f"Fluency: {result.audio_fluency_score} | "
            f"Overall: {result.overall_score}"
        )
        print(f"Audio Metrics: {result.audio_metrics}")
        print(f"Sample Errors ({len(result.errors)} shown): {result.errors[:4]}")
        print("Feedback:")
        for item in result.feedback:
            print(f"  - {item}")


if __name__ == "__main__":
    main()
