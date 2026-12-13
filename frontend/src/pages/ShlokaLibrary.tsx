import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { extractApiError, fetchShlokas } from "../api/client";
import type { Shloka } from "../types";

export default function ShlokaLibrary() {
  const navigate = useNavigate();
  const [shlokas, setShlokas] = useState<Shloka[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function loadShlokas() {
      try {
        const data = await fetchShlokas();
        if (!active) return;
        setShlokas(data);
        if (data.length > 0) {
          setSelectedId(data[0].id);
        }
      } catch (err) {
        if (active) setError(extractApiError(err));
      } finally {
        if (active) setLoading(false);
      }
    }
    loadShlokas();
    return () => {
      active = false;
    };
  }, []);

  const handlePractice = (id: number) => {
    navigate(`/analyzer?shlokaId=${id}`);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h2 className="text-2xl font-bold text-[#0d2818]">Shloka Library</h2>
          <p className="text-sm text-gray-600 mt-1">
            Select a Sanskrit shloka below to listen, recite, and analyze your
            pronunciation.
          </p>
        </div>
        {selectedId !== null && (
          <button
            type="button"
            onClick={() => handlePractice(selectedId)}
            className="rounded-lg bg-[#52b788] hover:bg-[#40916c] px-5 py-2.5 text-sm font-semibold text-[#0d2818] transition-colors shrink-0"
          >
            Start Practicing Selected
          </button>
        )}
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="rounded-xl bg-white p-6 shadow-sm border border-gray-200/80 text-sm text-gray-500">
          Loading shlokas from backend...
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {shlokas.map((shloka) => {
            const isSelected = shloka.id === selectedId;
            return (
              <div
                key={shloka.id}
                onClick={() => setSelectedId(shloka.id)}
                className={`cursor-pointer rounded-xl bg-white p-6 shadow-sm border transition-all ${
                  isSelected
                    ? "border-[#52b788] ring-2 ring-[#52b788]/30"
                    : "border-gray-200/80 hover:border-gray-300"
                }`}
              >
                <div className="flex items-start justify-between gap-3">
                  <h3 className="text-lg font-semibold text-[#0d2818]">
                    {shloka.title}
                  </h3>
                  <span className="rounded-full bg-emerald-50 border border-emerald-200 px-3 py-0.5 text-xs font-medium text-[#0d2818]">
                    {shloka.difficulty}
                  </span>
                </div>

                <p className="mt-3 text-lg leading-relaxed font-medium text-gray-900">
                  {shloka.sanskrit_text}
                </p>

                <p className="mt-2 text-xs italic text-gray-600">
                  {shloka.transliteration}
                </p>

                <p className="mt-3 text-sm text-gray-700">{shloka.meaning}</p>

                <div className="mt-4 pt-4 border-t border-gray-100 flex items-center justify-between">
                  <span
                    className={`text-xs font-medium ${
                      shloka.reference_audio_path
                        ? "text-[#40916c]"
                        : "text-amber-700"
                    }`}
                  >
                    {shloka.reference_audio_path
                      ? "Reference audio available"
                      : "Reference audio pending (text practice)"}
                  </span>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      handlePractice(shloka.id);
                    }}
                    className="rounded-lg bg-[#52b788] hover:bg-[#40916c] px-4 py-2 text-xs font-semibold text-[#0d2818] transition-colors"
                  >
                    Practice Shloka
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
