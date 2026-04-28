import { PhoneCall, Wifi, WifiOff } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { FinalSummaryModal } from "./components/FinalSummaryModal";
import { SummaryPanel } from "./components/SummaryPanel";
import { TranscriptPanel } from "./components/TranscriptPanel";
import { wsBase } from "./lib/api";
import { FinalSummary, LiveSummary, ServerEvent, TranscriptSegment } from "./lib/types";

const defaultSummary: LiveSummary = { action_items: [], decisions: [] };

export function App() {
  const [callSid, setCallSid] = useState("demo-call");
  const [activeCallSid, setActiveCallSid] = useState("demo-call");
  const [connected, setConnected] = useState(false);
  const [segments, setSegments] = useState<TranscriptSegment[]>([]);
  const [summary, setSummary] = useState<LiveSummary>(defaultSummary);
  const [finalSummary, setFinalSummary] = useState<FinalSummary | null>(null);

  const socketUrl = useMemo(() => `${wsBase}/ws/calls/${encodeURIComponent(activeCallSid)}`, [activeCallSid]);

  useEffect(() => {
    const socket = new WebSocket(socketUrl);
    socket.onopen = () => setConnected(true);
    socket.onclose = () => setConnected(false);
    socket.onerror = () => setConnected(false);
    socket.onmessage = (message) => {
      const event = JSON.parse(message.data) as ServerEvent;
      if (event.type === "transcript.segment") {
        setSegments((current) => [...current, event.payload]);
      }
      if (event.type === "summary.live") {
        setSummary(event.payload);
      }
      if (event.type === "summary.final") {
        setFinalSummary(event.payload);
      }
    };
    return () => socket.close();
  }, [socketUrl]);

  function switchCall() {
    setSegments([]);
    setSummary(defaultSummary);
    setFinalSummary(null);
    setActiveCallSid(callSid.trim() || "demo-call");
  }

  return (
    <main className="flex h-screen flex-col bg-white text-ink">
      <header className="flex min-h-16 items-center justify-between border-b border-line px-5">
        <div className="flex items-center gap-3">
          <div className="grid h-9 w-9 place-items-center rounded-md bg-accent text-white">
            <PhoneCall size={19} />
          </div>
          <div>
            <h1 className="text-base font-semibold">Japanese to English Call Assistant</h1>
            <p className="text-xs text-slate-500">Call SID: {activeCallSid}</p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <label className="sr-only" htmlFor="callSid">
            Call SID
          </label>
          <input
            id="callSid"
            value={callSid}
            onChange={(event) => setCallSid(event.target.value)}
            className="h-9 w-44 rounded-md border border-line px-3 text-sm outline-none focus:border-accent"
          />
          <button onClick={switchCall} className="text-button">
            Open
          </button>
          <span className={connected ? "status-connected" : "status-disconnected"}>
            {connected ? <Wifi size={16} /> : <WifiOff size={16} />}
            {connected ? "Connected" : "Disconnected"}
          </span>
        </div>
      </header>
      <div className="flex min-h-0 flex-1 flex-col lg:flex-row">
        <TranscriptPanel segments={segments} />
        <SummaryPanel callSid={activeCallSid} summary={summary} />
      </div>
      {finalSummary && <FinalSummaryModal summary={finalSummary} onClose={() => setFinalSummary(null)} />}
    </main>
  );
}
