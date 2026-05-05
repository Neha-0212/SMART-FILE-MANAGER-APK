import React from "react";
import { AlertTriangle, CheckCircle2 } from "lucide-react";

const STATUS_LABEL = {
  queued: "QUEUED",
  extracting: "EXTRACTING",
  chunking: "CHUNKING",
  embedding: "EMBEDDING",
  ready: "READY",
  error: "ERROR",
};

const STEPS = ["queued", "extracting", "chunking", "embedding", "ready"];

export default function StepBar({ status }) {
  if (status === "error") {
    return (
      <div className="mono text-[11px] text-accent flex items-center gap-1">
        <AlertTriangle size={12} strokeWidth={2.5} /> FAILED
      </div>
    );
  }
  if (status === "ready") {
    return (
      <div className="mono text-[11px] text-[#00B85C] flex items-center gap-1">
        <CheckCircle2 size={12} strokeWidth={2.5} /> READY
      </div>
    );
  }
  const idx = Math.max(0, STEPS.indexOf(status));
  const pct = ((idx + 1) / STEPS.length) * 100;
  return (
    <div className="mono text-[11px] text-ink flex flex-col gap-1">
      <span>{STATUS_LABEL[status] || status.toUpperCase()}</span>
      <div className="h-[6px] w-full bg-surface border border-ink relative overflow-hidden">
        <div
          className="h-full bg-ink transition-all duration-500"
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}
