import React from "react";
import { ArrowRight, Sparkles } from "lucide-react";

export default function SearchBar({
  query,
  setQuery,
  onSubmit,
  loading,
  synthesize,
  setSynthesize,
  canSearch,
}) {
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        if (canSearch && !loading) onSubmit();
      }}
      className="relative"
      data-testid="search-form"
    >
      <div className="flex items-end gap-4">
        <div className="flex-1 relative">
          <div className="heading text-[10px] uppercase tracking-[0.3em] text-secondary mb-2">
            /// Query
          </div>
          <input
            data-testid="search-input"
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={canSearch ? "ask anything across your corpus…" : "upload documents to begin"}
            disabled={!canSearch}
            className="w-full bg-transparent text-3xl md:text-5xl font-heading font-bold tracking-tight placeholder:text-ink/25 focus:outline-none border-0 border-b-4 border-ink focus:border-accent pb-3 caret-accent disabled:opacity-40"
          />
          {loading && (
            <div className="absolute left-0 right-0 bottom-0 h-[4px] pointer-events-none">
              <div className="ascii-bar h-full w-full opacity-80" />
            </div>
          )}
        </div>
        <button
          type="submit"
          disabled={!canSearch || loading || !query.trim()}
          className="shrink-0 bg-ink text-page p-4 mb-1 btn-invert disabled:opacity-30 disabled:cursor-not-allowed"
          title="Search"
          data-testid="search-submit"
        >
          <ArrowRight size={26} strokeWidth={2.8} />
        </button>
      </div>

      <div className="mt-3 flex items-center gap-4 flex-wrap">
        <label
          className="flex items-center gap-2 cursor-pointer select-none"
          data-testid="synthesize-toggle"
        >
          <span
            className={`w-4 h-4 border-2 border-ink flex items-center justify-center ${
              synthesize ? "bg-ink" : "bg-card"
            }`}
          >
            {synthesize && <span className="w-1.5 h-1.5 bg-accent" />}
          </span>
          <span className="mono text-[11px] uppercase tracking-widest flex items-center gap-1.5">
            <Sparkles size={12} strokeWidth={2.5} /> Synthesize answer (Groq)
          </span>
          <input
            type="checkbox"
            className="hidden"
            checked={synthesize}
            onChange={(e) => setSynthesize(e.target.checked)}
          />
        </label>
        <div className="mono text-[10px] text-secondary tracking-widest">
          PRESS <span className="bg-ink text-page px-1">⏎</span> TO RUN
        </div>
      </div>
    </form>
  );
}
