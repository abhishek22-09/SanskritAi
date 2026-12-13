export interface Shloka {
  id: number;
  title: string;
  sanskrit_text: string;
  transliteration: string;
  meaning: string;
  difficulty: string;
  reference_audio_path: string | null;
}

export interface AlignmentOp {
  op: "equal" | "replace" | "delete" | "insert";
  ref: string;
  pred: string;
}

export interface ErrorItem {
  type: string;
  expected: string;
  heard: string;
  message: string;
}

export interface AudioMetrics {
  duration_sec: number;
  active_speech_sec: number;
  speech_to_silence_ratio: number;
  rms_energy_mean: number;
  rms_energy_std: number;
  pitch_mean_hz: number | null;
  pitch_std_hz: number | null;
  voiced_ratio: number;
  duration_ratio_vs_ref: number | null;
}

export interface AnalyzeResponse {
  attempt_id: number;
  shloka_id: number;
  shloka_title: string;
  recognized_text: string;
  reference_text: string;
  text_similarity_score: number;
  audio_fluency_score: number;
  overall_score: number;
  character_error_rate: number;
  akshara_error_rate: number;
  akshara_alignment: AlignmentOp[];
  errors: ErrorItem[];
  audio_metrics: AudioMetrics;
  feedback: string[];
  created_at: string;
}

export interface AttemptSummary {
  attempt_id: number;
  shloka_id: number;
  shloka_title: string;
  recognized_text: string;
  overall_score: number;
  text_similarity_score: number;
  audio_fluency_score: number;
  character_error_rate: number;
  akshara_error_rate: number;
  created_at: string;
}

export interface AttemptDetail extends AnalyzeResponse {
  audio_path: string;
}
