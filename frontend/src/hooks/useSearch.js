import { useCallback, useState } from "react";
import { runSearch } from "../lib/api";

export default function useSearch() {
  const [query, setQuery] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [synthesize, setSynthesize] = useState(true);

  const submit = useCallback(async () => {
    const q = query.trim();
    if (!q) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const r = await runSearch(q, 8, synthesize);
      setResult(r);
    } catch (err) {
      setError(err?.response?.data?.detail || err?.message || "Search failed");
    } finally {
      setLoading(false);
    }
  }, [query, synthesize]);

  return {
    query,
    setQuery,
    result,
    loading,
    error,
    synthesize,
    setSynthesize,
    submit,
  };
}
