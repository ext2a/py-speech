import { TranscriptSegment } from "../lib/types";

function timestamp(ms: number) {
  const seconds = Math.floor(ms / 1000);
  const minutes = Math.floor(seconds / 60);
  return `${String(minutes).padStart(2, "0")}:${String(seconds % 60).padStart(2, "0")}`;
}

export function TranscriptPanel({ segments }: { segments: TranscriptSegment[] }) {
  return (
    <section className="flex min-h-0 flex-1 flex-col border-r border-line bg-white">
      <div className="flex h-14 items-center justify-between border-b border-line px-5">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-600">Live Transcript</h2>
        <span className="text-xs text-slate-500">{segments.length} segments</span>
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto px-5 py-4">
        {segments.length === 0 ? (
          <div className="grid h-full place-items-center text-sm text-slate-500">Waiting for call audio...</div>
        ) : (
          <div className="space-y-4">
            {segments.map((segment, index) => (
              <article key={`${segment.start_ms}-${index}`} className="rounded-md border border-line bg-panel p-4">
                <div className="mb-2 flex items-center gap-2 text-xs font-semibold text-slate-600">
                  <span>{segment.speaker}</span>
                  <span>[{timestamp(segment.start_ms)}]</span>
                </div>
                <p className="text-sm leading-6 text-ink">
                  <span className="mr-2" aria-label="Japanese">
                    JP
                  </span>
                  {segment.japanese_text}
                </p>
                <p className="mt-2 text-sm leading-6 text-slate-700">
                  <span className="mr-2" aria-label="English">
                    EN
                  </span>
                  {segment.english_text}
                </p>
              </article>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
