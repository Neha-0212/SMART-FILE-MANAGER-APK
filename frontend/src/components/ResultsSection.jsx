import React, { useMemo } from "react";
import AnswerCard from "./AnswerCard";
import PassageCard from "./PassageCard";

export default function ResultsSection({ result }) {
  const totalTimeMs = useMemo(() => {
    if (!result) return null;
    return (
      (result.retrieval_ms || 0) +
      (result.rerank_ms || 0) +
      (result.answer_latency_ms || 0)
    );
  }, [result]);

  if (!result) return null;

  return (
    <>
      <div className="flex items-center justify-between border-b-2 border-ink pb-3">
        <div className="heading text-xs uppercase tracking-[0.25em]">
          /// {result.passages.length} Retrieved Passages
        </div>
        <div className="mono text-[11px] text-secondary tracking-widest flex gap-4">
          <span>ret {result.retrieval_ms}ms</span>
          <span>rer {result.rerank_ms}ms</span>
          {totalTimeMs != null && <span>Σ {totalTimeMs}ms</span>}
        </div>
      </div>

      {result.answer && (
        <AnswerCard
          answer={result.answer}
          latencyMs={result.answer_latency_ms}
          query={result.query}
        />
      )}

      {result.passages.length === 0 ? (
        <div className="border-2 border-dashed border-ink p-10 text-center bg-card">
          <div className="heading text-2xl font-bold">No matches</div>
          <div className="mono text-[11px] text-secondary mt-2">
            Try rephrasing, broadening terms, or adding more documents.
          </div>
        </div>
      ) : (
        <div className="flex flex-col gap-5" data-testid="results-list">
          {result.passages.map((p, i) => (
            <PassageCard key={p.id} p={p} rank={i + 1} />
          ))}
        </div>
      )}
    </>
  );
}
