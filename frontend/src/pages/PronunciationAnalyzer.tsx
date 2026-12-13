import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import {
  analyzeRecitation,
  extractApiError,
  fetchShlokas,
  resolveReferenceAudioUrl,
} from "../api/client";
import AudioRecorder from "../components/AudioRecorder";
import type { Shloka } from "../types";

export default function PronunciationAnalyzer() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();

  const [shlokas, setShlokas] = useState<Shloka[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [recordedBlob, setRecordedBlob] = useState<Blob | null>(null);
  const [recordedFilename, setRecordedFilename] = useState("recitation.wav");

  const [loadingShlokas, setLoadingShlokas] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const list = await fetchShlokas();
        if (!active) return;
        setShlokas(list);
        const paramId = Number(searchParams.get("shlokaId"));
        const match = list.find((item) => item.id === paramId);
        setSelectedId(match ? match.id : list[0]?.id ?? null);
      } catch (err) {
        if (active) setError(extractApiError(err));
      } finally {
        if (active) setLoadingShlokas(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [searchParams]);

  const selectedShloka = shlokas.find((s) => s.id === selectedId) ?? null;
  const referenceAudioUrl = resolveReferenceAudioUrl(
    selectedShloka?.reference_audio_path ?? null
  );

  const handleSelectChange = (id: number) => {
    setSelectedId(id);
    setSearchParams({ shlokaId: String(id) });
    setError(null);
  };

  const handleSubmit = async () => {
    if (!selectedShloka || !recordedBlob) return;
    setAnalyzing(true);
    setError(null);
    try {
      const result = await analyzeRecitation(
        selectedShloka.id,
        recordedBlob,
        recordedFilename
      );
      navigate(`/results/${result.attempt_id}`, {
        state: { latestResult: result },
      });
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-[#0d2818]">
          Pronunciation Analyzer
        </h2>
        <p className="text-sm text-gray-600 mt-1">
          Listen to the reference, record your Sanskrit recitation, and run local
          AI pronunciation analysis.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {loadingShlokas ? (
        <div className="rounded-xl bg-white p-6 shadow-sm border border-gray-200/80 text-sm text-gray-500">
          Loading shloka data...
        </div>
      ) : (
        <>
          {/* Shloka Selector & Display */}
          <section className="rounded-xl bg-white p-6 shadow-sm border border-gray-200/80 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
              <label
                htmlFor="shloka-select"
                className="text-sm font-semibold text-[#0d2818]"
              >
                Selected Shloka
              </label>
              <select
                id="shloka-select"
                value={selectedId ?? ""}
                onChange={(e) => handleSelectChange(Number(e.target.value))}
                className="rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 focus:border-[#52b788] focus:outline-none"
              >
                {shlokas.map((shloka) => (
                  <option key={shloka.id} value={shloka.id}>
                    {shloka.title} ({shloka.difficulty})
                  </option>
                ))}
              </select>
            </div>

            {selectedShloka && (
              <div className="rounded-lg bg-gray-50 border border-gray-200 p-5 space-y-3">
                <p className="text-xl leading-relaxed font-semibold text-[#0d2818]">
                  {selectedShloka.sanskrit_text}
                </p>
                <p className="text-sm italic text-gray-600">
                  {selectedShloka.transliteration}
                </p>
                <p className="text-sm text-gray-700">{selectedShloka.meaning}</p>
              </div>
            )}

            {/* Reference Audio */}
            <div className="pt-2">
              <p className="text-xs font-semibold uppercase tracking-wider text-gray-500 mb-2">
                Reference Pronunciation
              </p>
              {referenceAudioUrl ? (
                <audio controls src={referenceAudioUrl} className="w-full" />
              ) : (
                <p className="text-xs text-amber-800 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2.5">
                  Reference audio is pending for this shloka. You can still
                  record and evaluate your recitation against the Sanskrit
                  reference text.
                </p>
              )}
            </div>
          </section>

          {/* Recording & Submission */}
          <section className="rounded-xl bg-white p-6 shadow-sm border border-gray-200/80 space-y-5">
            <h3 className="text-lg font-semibold text-[#0d2818]">
              Record Your Recitation
            </h3>

            <AudioRecorder
              disabled={analyzing}
              onRecordingStart={() => {
                setRecordedBlob(null);
                setError(null);
              }}
              onRecordingReady={(blob, filename) => {
                setRecordedBlob(blob);
                setRecordedFilename(filename);
                setError(null);
              }}
            />

            <div className="pt-2 border-t border-gray-100 flex flex-wrap items-center justify-between gap-3">
              <p className="text-xs text-gray-500">
                Audio is processed locally by PyTorch Wav2Vec2 + Librosa.
              </p>
              <button
                type="button"
                disabled={!recordedBlob || !selectedShloka || analyzing}
                onClick={handleSubmit}
                className="rounded-lg bg-[#52b788] hover:bg-[#40916c] disabled:opacity-50 px-6 py-2.5 text-sm font-semibold text-[#0d2818] transition-colors"
              >
                {analyzing ? "Analyzing Pronunciation..." : "Analyze Recitation"}
              </button>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
