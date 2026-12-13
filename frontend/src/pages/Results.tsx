import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import {
  extractApiError,
  fetchResultDetail,
  fetchResults,
  fetchShlokaById,
  resolveAttemptAudioUrl,
  resolveReferenceAudioUrl,
} from "../api/client";
import type {
  AnalyzeResponse,
  AttemptDetail,
  AttemptSummary,
  Shloka,
} from "../types";

function getPerformanceLabel(score: number): {
  label: string;
  badgeClass: string;
  summary: string;
} {
  if (score >= 85) {
    return {
      label: "Very Good",
      badgeClass: "bg-emerald-100 text-[#0d2818] border-emerald-300",
      summary:
        "Your recitation closely matches the reference text and flows steadily. This score is an approximate estimate.",
    };
  }
  if (score >= 70) {
    return {
      label: "Good",
      badgeClass: "bg-emerald-50 text-[#0d2818] border-emerald-200",
      summary:
        "Most syllables were recognized well with minor differences in clarity or pacing. This score is an approximate estimate.",
    };
  }
  if (score >= 50) {
    return {
      label: "Needs Practice",
      badgeClass: "bg-amber-50 text-amber-900 border-amber-200",
      summary:
        "Several syllables differed from the reference text; slow, clear articulation will help. This score is an approximate estimate.",
    };
  }
  return {
    label: "Keep Practicing",
    badgeClass: "bg-red-50 text-red-800 border-red-200",
    summary:
      "Many syllables were unclear or missed by the speech recognizer; try practicing phrase by phrase. This score is an approximate estimate.",
  };
}

function getFlowIndicator(fluencyScore: number): string {
  if (fluencyScore >= 85) return "Steady Flow";
  if (fluencyScore >= 65) return "Moderate Pauses";
  return "Irregular Pacing";
}

export default function Results() {
  const { attemptId } = useParams<{ attemptId?: string }>();
  const location = useLocation();
  const navigate = useNavigate();

  const stateResult = (
    location.state as { latestResult?: AnalyzeResponse } | null
  )?.latestResult;

  const [history, setHistory] = useState<AttemptSummary[]>([]);
  const [detail, setDetail] = useState<AnalyzeResponse | AttemptDetail | null>(
    stateResult ?? null
  );
  const [shloka, setShloka] = useState<Shloka | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [userAudioError, setUserAudioError] = useState(false);
  const [showTechnical, setShowTechnical] = useState(false);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError(null);
      setUserAudioError(false);
      try {
        const list = await fetchResults();
        if (!active) return;
        setHistory(list);

        const targetId = attemptId
          ? Number(attemptId)
          : list[0]?.attempt_id ?? null;

        if (targetId) {
          let activeDetail: AnalyzeResponse | AttemptDetail;
          if (stateResult && stateResult.attempt_id === targetId) {
            activeDetail = stateResult;
          } else {
            activeDetail = await fetchResultDetail(targetId);
          }
          if (!active) return;
          setDetail(activeDetail);

          try {
            const shlokaData = await fetchShlokaById(activeDetail.shloka_id);
            if (active) setShloka(shlokaData);
          } catch {
            if (active) setShloka(null);
          }
        } else {
          setDetail(null);
          setShloka(null);
        }
      } catch (err) {
        if (active) setError(extractApiError(err));
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [attemptId, stateResult]);

  const referenceAudioUrl = resolveReferenceAudioUrl(
    shloka?.reference_audio_path ?? null
  );
  const userAudioUrl = detail ? resolveAttemptAudioUrl(detail.attempt_id) : null;
  const perf = detail ? getPerformanceLabel(detail.overall_score) : null;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-[#0d2818]">Results Dashboard</h2>
        <p className="text-sm text-gray-600 mt-1">
          Review your recitation feedback, compare audio, and track progress.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="rounded-xl bg-white p-6 shadow-sm border border-gray-200/80 text-sm text-gray-500">
          Loading pronunciation results...
        </div>
      ) : !detail || !perf ? (
        <div className="rounded-xl bg-white p-8 shadow-sm border border-gray-200/80 text-center">
          <p className="text-sm text-gray-600">
            No saved pronunciation attempts found yet.
          </p>
          <Link
            to="/analyzer"
            className="inline-block mt-4 rounded-lg bg-[#52b788] hover:bg-[#40916c] px-5 py-2.5 text-sm font-semibold text-[#0d2818]"
          >
            Record Your First Attempt
          </Link>
        </div>
      ) : (
        <>
          {/* A. OVERALL PERFORMANCE */}
          <section className="rounded-xl bg-white p-6 shadow-sm border border-gray-200/80 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div className="space-y-2">
              <div className="flex flex-wrap items-center gap-3">
                <span className="text-xs font-semibold uppercase tracking-wider text-gray-500">
                  Overall Performance · {detail.shloka_title}
                </span>
                <span
                  className={`rounded-full border px-3 py-0.5 text-xs font-semibold ${perf.badgeClass}`}
                >
                  {perf.label}
                </span>
              </div>
              <p className="text-sm text-gray-700">{perf.summary}</p>
            </div>
            <div className="shrink-0 text-left sm:text-right">
              <p className="text-4xl font-bold text-[#0d2818]">
                {detail.overall_score.toFixed(1)}
                <span className="text-lg font-medium text-gray-500"> / 100</span>
              </p>
              <p className="text-xs text-gray-500 mt-0.5">
                Approximate Score
              </p>
            </div>
          </section>

          {/* B. LISTEN AND COMPARE */}
          <section className="rounded-xl bg-white p-6 shadow-sm border border-gray-200/80 space-y-4">
            <h3 className="text-lg font-semibold text-[#0d2818]">
              Listen and Compare
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="rounded-lg bg-gray-50 border border-gray-200 p-4 space-y-2">
                <p className="text-xs font-semibold uppercase tracking-wider text-gray-600">
                  Reference Pronunciation
                </p>
                {referenceAudioUrl ? (
                  <audio controls src={referenceAudioUrl} className="w-full" />
                ) : (
                  <p className="text-xs text-gray-500 py-2">
                    Reference audio is not available for this shloka yet.
                  </p>
                )}
              </div>

              <div className="rounded-lg bg-gray-50 border border-gray-200 p-4 space-y-2">
                <p className="text-xs font-semibold uppercase tracking-wider text-gray-600">
                  Your Recorded Recitation
                </p>
                {userAudioUrl && !userAudioError ? (
                  <audio
                    controls
                    src={userAudioUrl}
                    onError={() => setUserAudioError(true)}
                    className="w-full"
                  />
                ) : (
                  <p className="text-xs text-red-600 py-2">
                    Your recorded audio could not be loaded.
                  </p>
                )}
              </div>
            </div>
          </section>

          {/* C. PRONUNCIATION SUMMARY */}
          <section className="rounded-xl bg-white p-6 shadow-sm border border-gray-200/80 space-y-4">
            <h3 className="text-lg font-semibold text-[#0d2818]">
              Pronunciation Summary
            </h3>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div className="rounded-lg bg-gray-50 border border-gray-200 p-4">
                <div className="flex items-center justify-between text-sm">
                  <span className="font-medium text-gray-700">
                    Text Accuracy
                  </span>
                  <span className="font-bold text-[#0d2818]">
                    {detail.text_similarity_score.toFixed(1)}%
                  </span>
                </div>
                <div className="mt-2 h-2 w-full rounded-full bg-gray-200">
                  <div
                    className="h-2 rounded-full bg-[#52b788]"
                    style={{
                      width: `${Math.min(100, Math.max(0, detail.text_similarity_score))}%`,
                    }}
                  />
                </div>
              </div>

              <div className="rounded-lg bg-gray-50 border border-gray-200 p-4">
                <div className="flex items-center justify-between text-sm">
                  <span className="font-medium text-gray-700">
                    Recitation Flow
                  </span>
                  <span className="font-bold text-[#0d2818]">
                    {getFlowIndicator(detail.audio_fluency_score)}
                  </span>
                </div>
                <div className="mt-2 h-2 w-full rounded-full bg-gray-200">
                  <div
                    className="h-2 rounded-full bg-[#52b788]"
                    style={{
                      width: `${Math.min(100, Math.max(0, detail.audio_fluency_score))}%`,
                    }}
                  />
                </div>
              </div>

              <div className="rounded-lg bg-gray-50 border border-gray-200 p-4">
                <div className="flex items-center justify-between text-sm">
                  <span className="font-medium text-gray-700">
                    Overall Approx. Score
                  </span>
                  <span className="font-bold text-[#0d2818]">
                    {detail.overall_score.toFixed(1)}%
                  </span>
                </div>
                <div className="mt-2 h-2 w-full rounded-full bg-gray-200">
                  <div
                    className="h-2 rounded-full bg-[#0d2818]"
                    style={{
                      width: `${Math.min(100, Math.max(0, detail.overall_score))}%`,
                    }}
                  />
                </div>
              </div>
            </div>
          </section>

          {/* D. AREAS TO IMPROVE */}
          <section className="rounded-xl bg-white p-6 shadow-sm border border-gray-200/80 space-y-4">
            <h3 className="text-lg font-semibold text-[#0d2818]">
              Areas to Improve
            </h3>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="rounded-lg bg-gray-50 border border-gray-200 p-4">
                <p className="text-xs font-semibold uppercase text-gray-500 mb-1.5">
                  Reference Sanskrit Text
                </p>
                <p className="text-base leading-relaxed text-gray-900">
                  {detail.reference_text}
                </p>
              </div>
              <div className="rounded-lg bg-gray-50 border border-gray-200 p-4">
                <p className="text-xs font-semibold uppercase text-gray-500 mb-1.5">
                  What Was Recognized
                </p>
                <p className="text-base leading-relaxed text-gray-900">
                  {detail.recognized_text || "—"}
                </p>
              </div>
            </div>

            <ul className="space-y-2 text-sm text-gray-700 list-disc pl-5">
              {detail.feedback.map((item, idx) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
          </section>

          {/* E. PRACTICE AGAIN */}
          <section className="rounded-xl bg-white p-6 shadow-sm border border-gray-200/80 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div>
              <h3 className="text-base font-semibold text-[#0d2818]">
                Practice Again
              </h3>
              <p className="text-sm text-gray-600">
                Record another attempt for {detail.shloka_title} to improve your
                score.
              </p>
            </div>
            <button
              type="button"
              onClick={() => navigate(`/analyzer?shlokaId=${detail.shloka_id}`)}
              className="rounded-lg bg-[#52b788] hover:bg-[#40916c] px-6 py-2.5 text-sm font-semibold text-[#0d2818] transition-colors shrink-0"
            >
              Retry This Shloka
            </button>
          </section>

          {/* F. TECHNICAL DETAILS (Collapsed by default) */}
          <section className="rounded-xl bg-white p-6 shadow-sm border border-gray-200/80">
            <button
              type="button"
              onClick={() => setShowTechnical((prev) => !prev)}
              className="w-full flex items-center justify-between text-left"
            >
              <div>
                <h3 className="text-base font-semibold text-[#0d2818]">
                  Technical Details
                </h3>
                <p className="text-xs text-gray-500">
                  Error rates, acoustic signal metrics, and syllable-level
                  alignment
                </p>
              </div>
              <span className="rounded-md border border-gray-300 px-3 py-1 text-xs font-medium text-gray-700 hover:bg-gray-50">
                {showTechnical ? "Hide" : "Show"}
              </span>
            </button>

            {showTechnical && (
              <div className="mt-5 pt-5 border-t border-gray-200 space-y-5">
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-sm">
                  <div className="rounded-lg bg-gray-50 p-3">
                    <p className="text-xs text-gray-500">Character Error Rate</p>
                    <p className="font-semibold text-gray-900">
                      {(detail.character_error_rate * 100).toFixed(1)}%
                    </p>
                  </div>
                  <div className="rounded-lg bg-gray-50 p-3">
                    <p className="text-xs text-gray-500">Akshara Error Rate</p>
                    <p className="font-semibold text-gray-900">
                      {(detail.akshara_error_rate * 100).toFixed(1)}%
                    </p>
                  </div>
                  <div className="rounded-lg bg-gray-50 p-3">
                    <p className="text-xs text-gray-500">RMS Energy (Mean)</p>
                    <p className="font-semibold text-gray-900">
                      {detail.audio_metrics.rms_energy_mean}
                    </p>
                  </div>
                  <div className="rounded-lg bg-gray-50 p-3">
                    <p className="text-xs text-gray-500">Median Pitch (F0)</p>
                    <p className="font-semibold text-gray-900">
                      {detail.audio_metrics.pitch_mean_hz !== null
                        ? `${detail.audio_metrics.pitch_mean_hz} Hz`
                        : "N/A"}
                    </p>
                  </div>
                </div>

                <p className="text-xs text-gray-500">
                  Note: RMS energy and pitch (F0) are acoustic signal metrics
                  reflecting volume and vocal cadence; they do not directly
                  measure Sanskrit phonetic correctness.
                </p>

                <div>
                  <p className="text-xs font-semibold uppercase text-gray-500 mb-2">
                    Detailed Akshara Alignment
                  </p>
                  <div className="flex flex-wrap gap-1.5 rounded-lg border border-gray-200 bg-gray-50 p-3">
                    {detail.akshara_alignment.map((op, idx) => {
                      if (op.op === "equal") {
                        return (
                          <span
                            key={idx}
                            className="rounded px-1.5 py-0.5 text-sm bg-emerald-100 text-[#0d2818]"
                          >
                            {op.ref}
                          </span>
                        );
                      }
                      if (op.op === "replace") {
                        return (
                          <span
                            key={idx}
                            title={`Expected: ${op.ref} | Heard: ${op.pred}`}
                            className="rounded px-1.5 py-0.5 text-sm bg-amber-100 text-amber-900 border border-amber-300"
                          >
                            {op.ref} → {op.pred}
                          </span>
                        );
                      }
                      if (op.op === "delete") {
                        return (
                          <span
                            key={idx}
                            title={`Missed syllable: ${op.ref}`}
                            className="rounded px-1.5 py-0.5 text-sm bg-red-100 text-red-800 line-through"
                          >
                            {op.ref}
                          </span>
                        );
                      }
                      return (
                        <span
                          key={idx}
                          title={`Extra syllable: ${op.pred}`}
                          className="rounded px-1.5 py-0.5 text-sm bg-blue-100 text-blue-800"
                        >
                          +{op.pred}
                        </span>
                      );
                    })}
                  </div>
                </div>
              </div>
            )}
          </section>
        </>
      )}

      {/* Previous Attempts History */}
      {history.length > 0 && (
        <section className="rounded-xl bg-white p-6 shadow-sm border border-gray-200/80">
          <h3 className="text-lg font-semibold text-[#0d2818] mb-4">
            Previous Attempts
          </h3>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-gray-200 text-xs uppercase text-gray-500">
                  <th className="py-2.5 pr-4">Attempt</th>
                  <th className="py-2.5 pr-4">Shloka</th>
                  <th className="py-2.5 pr-4">Date</th>
                  <th className="py-2.5 pr-4">Overall Score</th>
                  <th className="py-2.5 text-right">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {history.map((item) => (
                  <tr
                    key={item.attempt_id}
                    className={`hover:bg-gray-50/70 ${
                      detail?.attempt_id === item.attempt_id
                        ? "bg-emerald-50/50"
                        : ""
                    }`}
                  >
                    <td className="py-2.5 pr-4 text-gray-600">
                      #{item.attempt_id}
                    </td>
                    <td className="py-2.5 pr-4 font-medium text-gray-900">
                      {item.shloka_title}
                    </td>
                    <td className="py-2.5 pr-4 text-gray-500">
                      {item.created_at}
                    </td>
                    <td className="py-2.5 pr-4 font-semibold text-[#0d2818]">
                      {item.overall_score.toFixed(1)}%
                    </td>
                    <td className="py-2.5 text-right">
                      <Link
                        to={`/results/${item.attempt_id}`}
                        className="text-xs font-semibold text-[#40916c] hover:underline"
                      >
                        View
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
