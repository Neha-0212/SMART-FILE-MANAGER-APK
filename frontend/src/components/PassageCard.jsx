import React from "react";
import { FileText, Hash } from "lucide-react";
import { highlightText, truncate } from "../lib/utils";

function Metric({ label, value, accent }) {
  return (
    <div className="flex flex-col border border-ink px-3 py-2 bg-page">
      <span className="mono text-[9px] tracking-widest text-secondary">{label}</span>
      <span className={`mono text-[13px] font-bold ${accent ? "text-accent" : "text-ink"}`}>
        {value}
      </span>
    </div>
  );
}

export default function PassageCard({ p, rank }) {
  return (
    <article
      className="bg-card border border-ink p-5 hover-lift rise"
      data-testid={`passage-${rank}`}
    >
      <div className="flex items-start justify-between gap-4 mb-3">
        <div className="flex items-start gap-3 min-w-0">
          <div className="mono text-[11px] bg-ink text-page px-2 py-1 shrink-0">
            #{String(rank).padStart(2, "0")}
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2 text-sm font-semibold truncate">
              <FileText size={14} strokeWidth={2.5} />
              <span className="truncate" title={p.filename}>{p.filename}</span>
            </div>
            <div className="mono text-[10px] text-secondary mt-1 flex items-center gap-1.5">
              <Hash size={10} strokeWidth={2.5} /> p.{p.page} · chunk {p.id.slice(0, 8)}
            </div>
          </div>
        </div>
        <div className="flex flex-col items-end shrink-0">
          <span className="mono text-[9px] tracking-widest text-secondary">FINAL</span>
          <span className="mono text-2xl font-black text-accent leading-none">
            {p.final_score.toFixed(3)}
          </span>
        </div>
      </div>

      <p className="text-[15px] leading-relaxed text-ink">
        {highlightText(truncate(p.text, 720), p.highlights)}
      </p>

      <div className="grid grid-cols-3 gap-2 mt-4 border-t border-ink pt-4">
        <Metric label="BM25" value={p.bm25_score.toFixed(2)} />
        <Metric label="VECTOR" value={p.vector_score.toFixed(3)} />
        <Metric label="RERANK" value={p.rerank_score.toFixed(2)} accent />
      </div>
    </article>
  );
}
