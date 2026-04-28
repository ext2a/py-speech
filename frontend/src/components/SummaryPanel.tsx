import { Download } from "lucide-react";
import { exportUrl } from "../lib/api";
import { LiveSummary } from "../lib/types";

export function SummaryPanel({ callSid, summary }: { callSid: string; summary: LiveSummary }) {
  return (
    <aside className="flex w-full flex-col bg-panel lg:w-[390px]">
      <div className="flex h-14 items-center justify-between border-b border-line px-5">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-600">Live Summary</h2>
        <div className="flex gap-2">
          <a className="icon-button" title="Export JSON" href={exportUrl(callSid, "json")}>
            <Download size={17} />
            <span>JSON</span>
          </a>
          <a className="icon-button" title="Export PDF" href={exportUrl(callSid, "pdf")}>
            <Download size={17} />
            <span>PDF</span>
          </a>
        </div>
      </div>
      <div className="space-y-6 overflow-y-auto px-5 py-5">
        <SummaryList title="Action Items so far" items={summary.action_items} empty="No action items yet." />
        <SummaryList title="Decisions so far" items={summary.decisions} empty="No decisions yet." />
      </div>
    </aside>
  );
}

function SummaryList({ title, items, empty }: { title: string; items: string[]; empty: string }) {
  return (
    <section>
      <h3 className="mb-3 text-sm font-semibold text-ink">{title}</h3>
      {items.length === 0 ? (
        <p className="text-sm text-slate-500">{empty}</p>
      ) : (
        <ul className="space-y-2 text-sm leading-6 text-slate-700">
          {items.map((item, index) => (
            <li key={`${item}-${index}`} className="border-l-2 border-accent pl-3">
              {item}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
