import { useCallback, useEffect, useRef, useState } from "react";
import { fetchStats, listDocuments } from "../lib/api";

const PROCESSING = (d) => !["ready", "error"].includes(d.status);
const POLL_MS = 1500;

export default function useDocumentsState() {
  const [documents, setDocuments] = useState([]);
  const [stats, setStats] = useState(null);
  const [loadError, setLoadError] = useState(null);
  const pollRef = useRef(null);

  const refreshAll = useCallback(async () => {
    try {
      const [docs, s] = await Promise.all([listDocuments(), fetchStats()]);
      setDocuments(docs);
      setStats(s);
      setLoadError(null);
    } catch (err) {
      setLoadError(err?.message || "Failed to load");
    }
  }, []);

  useEffect(() => {
    refreshAll();
  }, [refreshAll]);

  useEffect(() => {
    const processing = documents.some(PROCESSING);
    const clear = () => {
      if (pollRef.current) {
        clearInterval(pollRef.current);
        pollRef.current = null;
      }
    };
    if (processing && !pollRef.current) {
      pollRef.current = setInterval(refreshAll, POLL_MS);
    } else if (!processing) {
      clear();
    }
    return clear;
  }, [documents, refreshAll]);

  return { documents, stats, loadError, refreshAll };
}
