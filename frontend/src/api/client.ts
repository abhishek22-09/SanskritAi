import axios from "axios";
import type {
  AnalyzeResponse,
  AttemptDetail,
  AttemptSummary,
  Shloka,
} from "../types";

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 120000,
});

export function extractApiError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string" && detail.trim().length > 0) {
      return detail;
    }
    if (error.message) {
      return error.message;
    }
  }
  return "An unexpected error occurred while communicating with the backend.";
}

export async function fetchShlokas(): Promise<Shloka[]> {
  const { data } = await api.get<Shloka[]>("/api/shlokas");
  return data;
}

export async function fetchShlokaById(shlokaId: number): Promise<Shloka> {
  const { data } = await api.get<Shloka>(`/api/shlokas/${shlokaId}`);
  return data;
}

export async function analyzeRecitation(
  shlokaId: number,
  audioBlob: Blob,
  filename = "recording.wav"
): Promise<AnalyzeResponse> {
  const formData = new FormData();
  formData.append("shloka_id", String(shlokaId));
  formData.append("audio", audioBlob, filename);

  const { data } = await api.post<AnalyzeResponse>("/api/analyze", formData);
  return data;
}

export async function fetchResults(): Promise<AttemptSummary[]> {
  const { data } = await api.get<AttemptSummary[]>("/api/results");
  return data;
}

export async function fetchResultDetail(
  attemptId: number
): Promise<AttemptDetail> {
  const { data } = await api.get<AttemptDetail>(`/api/results/${attemptId}`);
  return data;
}

export function resolveReferenceAudioUrl(
  referenceAudioPath: string | null
): string | null {
  if (!referenceAudioPath) return null;
  if (referenceAudioPath.startsWith("http")) return referenceAudioPath;
  return `${API_BASE_URL}${referenceAudioPath}`;
}

export function resolveAttemptAudioUrl(attemptId: number): string {
  return `${API_BASE_URL}/api/results/${attemptId}/audio`;
}
