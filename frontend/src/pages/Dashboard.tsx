import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { extractApiError, fetchResults, fetchShlokas } from "../api/client";
import type { AttemptSummary, Shloka } from "../types";

export default function Dashboard() {
  const [attempts, setAttempts] = useState<AttemptSummary[]>([]);
  const [shlokas, setShlokas] = useState<Shloka[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function loadData() {
      try {
        const [resultsData, shlokasData] = await Promise.all([
          fetchResults(),
          fetchShlokas(),
        ]);
        if (!active) return;
        setAttempts(resultsData);
        setShlokas(shlokasData);
      } catch (err) {
        if (active) setError(extractApiError(err));
      } finally {
        if (active) setLoading(false);
      }
    }
    loadData();
    return () => {
      active = false;
    };
  }, []);

  const totalAttempts = attempts.length;
  const averageScore =
    totalAttempts > 0
      ? (
          attempts.reduce((sum, item) => sum + item.overall_score, 0) /
          totalAttempts
        ).toFixed(1)
      : "—";

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <section className="rounded-xl bg-white p-6 shadow-sm border border-gray-200/80 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-[#0d2818]">
            Welcome to Sanskrit Shloka Pronunciation Analyzer
          </h2>
          <p className="text-sm text-gray-600 mt-1">
            Practice classical Sanskrit shlokas with local Wav2Vec2 speech
            recognition and Librosa acoustic analysis.
          </p>
        </div>
        <div className="flex flex-wrap gap-3 shrink-0">
          <Link
            to="/library"
            className="rounded-lg border border-gray-300 bg-white hover:bg-gray-50 px-4 py-2.5 text-sm font-medium text-gray-700 transition-colors"
          >
            Browse Shlokas
          </Link>
          <Link
            to="/analyzer"
            className="rounded-lg bg-[#52b788] hover:bg-[#40916c] px-5 py-2.5 text-sm font-semibold text-[#0d2818] transition-colors"
          >
            Start Practice
          </Link>
        </div>
      </section>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Summary Cards */}
      <section className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="rounded-xl bg-white p-5 shadow-sm border border-gray-200/80">
          <p className="text-xs font-semibold uppercase tracking-wider text-gray-500">
            Total Practice Attempts
          </p>
          <p className="text-3xl font-bold text-[#0d2818] mt-2">
            {loading ? "..." : totalAttempts}
          </p>
        </div>

        <div className="rounded-xl bg-white p-5 shadow-sm border border-gray-200/80">
          <p className="text-xs font-semibold uppercase tracking-wider text-gray-500">
            Average Pronunciation Score
          </p>
          <p className="text-3xl font-bold text-[#0d2818] mt-2">
            {loading ? "..." : totalAttempts > 0 ? `${averageScore}%` : "—"}
          </p>
        </div>

        <div className="rounded-xl bg-white p-5 shadow-sm border border-gray-200/80">
          <p className="text-xs font-semibold uppercase tracking-wider text-gray-500">
            Available Shlokas
          </p>
          <p className="text-3xl font-bold text-[#0d2818] mt-2">
            {loading ? "..." : shlokas.length}
          </p>
        </div>
      </section>

      {/* Recent Activity */}
      <section className="rounded-xl bg-white p-6 shadow-sm border border-gray-200/80">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-[#0d2818]">
            Recent Practice Activity
          </h3>
          <Link
            to="/results"
            className="text-sm font-medium text-[#40916c] hover:underline"
          >
            View All Results
          </Link>
        </div>

        {loading ? (
          <p className="text-sm text-gray-500">Loading recent attempts...</p>
        ) : attempts.length === 0 ? (
          <div className="rounded-lg bg-gray-50 border border-dashed border-gray-300 p-6 text-center">
            <p className="text-sm text-gray-600">
              No practice attempts recorded yet.
            </p>
            <Link
              to="/library"
              className="inline-block mt-3 rounded-lg bg-[#52b788] hover:bg-[#40916c] px-4 py-2 text-sm font-semibold text-[#0d2818]"
            >
              Select a Shloka to Begin
            </Link>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-gray-200 text-xs uppercase text-gray-500">
                  <th className="py-2.5 pr-4">Shloka</th>
                  <th className="py-2.5 pr-4">Date</th>
                  <th className="py-2.5 pr-4">Text Sim.</th>
                  <th className="py-2.5 pr-4">Fluency</th>
                  <th className="py-2.5 pr-4">Overall</th>
                  <th className="py-2.5 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {attempts.slice(0, 5).map((attempt) => (
                  <tr key={attempt.attempt_id} className="hover:bg-gray-50/70">
                    <td className="py-3 pr-4 font-medium text-gray-900">
                      {attempt.shloka_title}
                    </td>
                    <td className="py-3 pr-4 text-gray-500">
                      {attempt.created_at}
                    </td>
                    <td className="py-3 pr-4">
                      {attempt.text_similarity_score.toFixed(1)}%
                    </td>
                    <td className="py-3 pr-4">
                      {attempt.audio_fluency_score.toFixed(1)}%
                    </td>
                    <td className="py-3 pr-4 font-semibold text-[#0d2818]">
                      {attempt.overall_score.toFixed(1)}%
                    </td>
                    <td className="py-3 text-right">
                      <Link
                        to={`/results/${attempt.attempt_id}`}
                        className="text-xs font-semibold text-[#40916c] hover:underline"
                      >
                        Inspect
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
