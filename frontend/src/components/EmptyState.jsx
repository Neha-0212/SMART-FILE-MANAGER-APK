import React from "react";
import { Search } from "lucide-react";

const STEPS = [
  { k: "01", t: "Extract", d: "PDF · DOCX · TXT" },
  { k: "02", t: "Index", d: "BM25 + MiniLM 384d" },
  { k: "03", t: "Rerank", d: "ms-marco cross-encoder" },
];

export default function EmptyState({ canSearch }) {
  return (
    <div
      className="border-2 border-dashed border-ink bg-card p-10 md:p-14"
      data-testid="empty-state"
    >
      <div className="flex items-start gap-4">
        <div className="bg-ink text-page p-2">
          <Search size={20} strokeWidth={2.8} />
        </div>
        <div>
          <div className="heading text-3xl md:text-4xl font-black tracking-tight leading-tight">
            {canSearch
              ? "Ready. Ask a question."
              : "Upload documents to build your index."}
          </div>
          <div className="mono text-[11px] text-secondary mt-3 leading-relaxed max-w-xl">
            Every query runs BM25 lexical search, dense embedding search, takes the union of
            candidates, then applies a cross-encoder rerank. Scores are surfaced so you can
            audit why each passage ranked.
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mt-6">
            {STEPS.map((s) => (
              <div key={s.k} className="border border-ink p-3 bg-page">
                <div className="mono text-[10px] text-secondary">{s.k}</div>
                <div className="heading text-sm font-bold mt-1">{s.t}</div>
                <div className="mono text-[10px] text-secondary mt-1">{s.d}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
