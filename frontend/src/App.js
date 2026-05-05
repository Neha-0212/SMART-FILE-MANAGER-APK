import React from "react";
import SearchBar from "./components/SearchBar";
import StatsPanel from "./components/StatsPanel";
import DocumentPanel from "./components/DocumentPanel";
import AppHeader from "./components/AppHeader";
import EmptyState from "./components/EmptyState";
import LoadingBlock from "./components/LoadingBlock";
import ResultsSection from "./components/ResultsSection";
import useDocumentsState from "./hooks/useDocumentsState";
import useSearch from "./hooks/useSearch";
import { AlertCircle } from "lucide-react";

export default function App() {
  const { documents, stats, loadError, refreshAll } = useDocumentsState();
  const search = useSearch();

  const canSearch = (stats?.num_chunks || 0) > 0;
  const bannerError = search.error || loadError;
  const showEmpty = !search.result && !search.loading && !bannerError;

  return (
    <div className="min-h-screen bg-page text-ink">
      <AppHeader chunkCount={stats?.num_chunks} />

      <main className="max-w-[1440px] mx-auto px-6 md:px-10 py-10">
        <div className="grid grid-cols-1 md:grid-cols-12 gap-10">
          <aside className="md:col-span-4 lg:col-span-3 flex flex-col gap-8">
            <StatsPanel stats={stats} />
            <DocumentPanel documents={documents} onChange={refreshAll} />
          </aside>

          <section className="md:col-span-8 lg:col-span-9 flex flex-col gap-10">
            <SearchBar
              query={search.query}
              setQuery={search.setQuery}
              onSubmit={search.submit}
              loading={search.loading}
              synthesize={search.synthesize}
              setSynthesize={search.setSynthesize}
              canSearch={canSearch}
            />

            {bannerError && (
              <div
                className="border-2 border-ink bg-highlight p-4 flex items-center gap-3"
                data-testid="error-banner"
              >
                <AlertCircle size={18} strokeWidth={2.5} className="text-accent" />
                <div className="mono text-sm">{bannerError}</div>
              </div>
            )}

            {showEmpty && <EmptyState canSearch={canSearch} />}
            {search.loading && <LoadingBlock />}
            <ResultsSection result={search.result} />
          </section>
        </div>
      </main>

      <footer className="border-t border-ink mt-20">
        <div className="max-w-[1440px] mx-auto px-6 md:px-10 py-6 mono text-[10px] text-secondary flex justify-between">
          <span>GREP/CORPUS · v1.0</span>
          <span>offline embeddings · no data leaves your index</span>
        </div>
      </footer>
    </div>
  );
}
