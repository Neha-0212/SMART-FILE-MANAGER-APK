import React, { useCallback, useMemo, useState } from "react";
import UploadDropzone from "./UploadDropzone";
import IngestionQueue from "./IngestionQueue";
import LibraryList from "./LibraryList";
import { deleteDocument, uploadDocument } from "../lib/api";

const TERMINAL_STATUSES = new Set(["ready", "error"]);
const isProcessing = (d) => !TERMINAL_STATUSES.has(d.status);

export default function DocumentPanel({ documents, onChange }) {
  const [uploading, setUploading] = useState([]);

  const handleDrop = useCallback(
    async (files) => {
      for (const f of files) {
        const key = `${f.name}-${f.size}-${Date.now()}`;
        setUploading((u) => [...u, { key, name: f.name, progress: 0 }]);
        try {
          await uploadDocument(f, (p) =>
            setUploading((u) =>
              u.map((x) => (x.key === key ? { ...x, progress: p } : x))
            )
          );
          setUploading((u) => u.filter((x) => x.key !== key));
          onChange?.();
        } catch (err) {
          const msg = err?.response?.data?.detail || "Upload failed";
          setUploading((u) =>
            u.map((x) => (x.key === key ? { ...x, error: msg } : x))
          );
        }
      }
    },
    [onChange]
  );

  const handleDelete = useCallback(
    async (id) => {
      await deleteDocument(id);
      onChange?.();
    },
    [onChange]
  );

  const processing = useMemo(
    () => documents.filter(isProcessing),
    [documents]
  );
  const libraryItems = useMemo(
    () => documents.filter((d) => TERMINAL_STATUSES.has(d.status)),
    [documents]
  );
  const readyCount = useMemo(
    () => documents.filter((d) => d.status === "ready").length,
    [documents]
  );

  return (
    <div className="flex flex-col gap-6" data-testid="document-panel">
      <UploadDropzone onDrop={handleDrop} />
      <IngestionQueue uploading={uploading} processing={processing} />
      <LibraryList
        items={libraryItems}
        totalDocs={documents.length}
        readyCount={readyCount}
        onDelete={handleDelete}
      />
    </div>
  );
}
