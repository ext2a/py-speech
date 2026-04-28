import { X } from "lucide-react";
import { FinalSummary } from "../lib/types";

export function FinalSummaryModal({ summary, onClose }: { summary: FinalSummary; onClose: () => void }) {
  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-black/40 px-4">
      <div className="max-h-[88vh] w-full max-w-2xl overflow-y-auto rounded-md bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b border-line px-5 py-4">
          <div>
            <h2 className="text-lg font-semibold text-ink">Final Summary</h2>
            <p className="text-sm text-slate-500">
              {summary.date} · {summary.duration_seconds ?? "unknown"} seconds
            </p>
          </div>
          <button className="square-button" title="Close" onClick={onClose}>
            <X size={18} />
          </button>
        </div>
        <div className="space-y-6 px-5 py-5">
          <FinalList title="Action Items" items={summary.action_items} />
          <FinalList title="Decisions Made" items={summary.decisions} />
        </div>
      </div>
    </div>
  );
}

function FinalList({ title, items }: { title: string; items: string[] }) {
  return (
    <section>
      <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-600">{title}</h3>
      {items.length === 0 ? (
        <p className="text-sm text-slate-500">None detected.</p>
      ) : (
        <ul className="space-y-2 text-sm leading-6 text-slate-700">
          {items.map((item, index) => (
            <li key={`${item}-${index}`} className="rounded-md border border-line bg-panel p-3">
              {item}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
