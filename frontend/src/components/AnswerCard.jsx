import React from "react";
import { Sparkles, Clock } from "lucide-react";

export default function AnswerCard({ answer, latencyMs, query }) {
  return (
    <div
      className="bg-card border-2 border-ink shadow-brutlg p-6 md:p-8 mb-10 rise"
      data-testid="answer-card"
    >
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <div className="bg-accent text-page p-1.5">
            <Sparkles size={14} strokeWidth={2.8} />
          </div>
          <span className="heading text-[11px] uppercase tracking-[0.3em] font-bold">
            Synthesized Answer
          </span>
        </div>
        {latencyMs != null && (
          <span className="mono text-[11px] text-secondary flex items-center gap-1">
            <Clock size={11} strokeWidth={2.5} /> {latencyMs}ms
          </span>
        )}
      </div>
      <div className="text-lg md:text-xl leading-relaxed text-ink whitespace-pre-wrap">
        {answer}
      </div>
    </div>
  );
}
