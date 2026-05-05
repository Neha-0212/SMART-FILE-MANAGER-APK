import React from "react";
import { Terminal } from "lucide-react";

export default function AppHeader({ chunkCount }) {
  return (
    <header className="border-b-2 border-ink bg-page">
      <div className="max-w-[1440px] mx-auto px-6 md:px-10 py-5 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="bg-ink text-page px-2 py-1">
            <Terminal size={16} strokeWidth={2.8} />
          </div>
          <div>
            <div className="heading text-lg font-black tracking-tight leading-none">
              GREP<span className="text-accent">/</span>CORPUS
            </div>
            <div className="mono text-[10px] uppercase tracking-[0.25em] text-secondary mt-1">
              Hybrid Retrieval · BM25 + Vectors + Rerank
            </div>
          </div>
        </div>
        <div className="hidden md:flex items-center gap-4 mono text-[11px] uppercase tracking-widest">
          <a
            href="https://www.sbert.net/"
            target="_blank"
            rel="noreferrer"
            className="hover:text-accent"
          >
            sbert
          </a>
          <span className="text-secondary">·</span>
          <a
            href="https://github.com/dorianbrown/rank_bm25"
            target="_blank"
            rel="noreferrer"
            className="hover:text-accent"
          >
            rank_bm25
          </a>
          <span className="text-secondary">·</span>
          <span>{chunkCount ?? 0} chunks</span>
        </div>
      </div>
    </header>
  );
}
