import React from "react";

const STAGES = ["tokenize+bm25", "embed(query)", "vector_topk", "cross_encode_rerank"];

export default function LoadingBlock() {
  return (
    <div className="border-2 border-ink bg-card p-6" data-testid="loading-block">
      <div className="mono text-[11px] uppercase tracking-widest mb-3">
        // running hybrid pipeline
      </div>
      <div className="flex flex-col gap-2">
        {STAGES.map((s, i) => (
          <div key={s} className="flex items-center gap-3">
            <span className="mono text-[11px] w-44">{s.padEnd(20, " ")}</span>
            <div className="flex-1 h-[6px] bg-surface border border-ink relative overflow-hidden">
              <div
                className="ascii-bar h-full w-full opacity-90"
                style={{ animationDelay: `${i * 90}ms` }}
              />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
