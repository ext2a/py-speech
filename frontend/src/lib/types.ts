export type TranscriptSegment = {
  call_sid: string;
  speaker: string;
  start_ms: number;
  end_ms: number;
  japanese_text: string;
  english_text: string;
  confidence?: number | null;
};

export type LiveSummary = {
  action_items: string[];
  decisions: string[];
  updated_at?: string;
};

export type FinalSummary = {
  call_sid: string;
  date: string;
  duration_seconds?: number | null;
  speakers: string[];
  action_items: string[];
  decisions: string[];
};

export type ServerEvent =
  | { type: "transcript.segment"; payload: TranscriptSegment }
  | { type: "summary.live"; payload: LiveSummary }
  | { type: "summary.final"; payload: FinalSummary };
