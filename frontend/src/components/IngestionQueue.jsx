import React from "react";
import StepBar from "./StepBar";
import { formatBytes } from "../lib/utils";

function UploadRow({ item }) {
  return (
    <div className="border border-ink bg-card p-3">
      <div className="flex items-center justify-between gap-2">
        <div className="truncate text-sm font-medium">{item.name}</div>
        <div className="mono text-[11px]">{item.error ? "ERR" : `${item.progress}%`}</div>
      </div>
      <div className="h-[6px] w-full bg-surface border border-ink mt-2 relative overflow-hidden">
        <div
          className="h-full bg-ink transition-all duration-300"
          style={{ width: `${item.progress}%` }}
        />
      </div>
      {item.error && <div className="mono text-[11px] text-accent mt-2">{item.error}</div>}
    </div>
  );
}

function ProcessingRow({ doc }) {
  return (
    <div className="border border-ink bg-card p-3">
      <div className="flex items-center justify-between gap-2">
        <div className="truncate text-sm font-medium">{doc.filename}</div>
        <div className="mono text-[11px]">{formatBytes(doc.size_bytes)}</div>
      </div>
      <div className="mt-2">
        <StepBar status={doc.status} />
      </div>
    </div>
  );
}

export default function IngestionQueue({ uploading, processing }) {
  if (uploading.length === 0 && processing.length === 0) return null;
  return (
    <div>
      <div className="heading text-xs uppercase tracking-[0.25em] text-secondary mb-3">
        /// Ingestion Queue
      </div>
      <div className="flex flex-col gap-3" data-testid="ingestion-queue">
        {uploading.map((u) => (
          <UploadRow key={u.key} item={u} />
        ))}
        {processing.map((d) => (
          <ProcessingRow key={d.id} doc={d} />
        ))}
      </div>
    </div>
  );
}
