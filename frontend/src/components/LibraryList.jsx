import React from "react";
import { FileText, Trash2 } from "lucide-react";
import { formatBytes } from "../lib/utils";

function LibraryRow({ doc, onDelete }) {
  const isError = doc.status === "error";
  return (
    <li
      className="border-b border-ink py-3 flex items-start gap-3 group hover:bg-surface px-2 -mx-2"
      data-testid={`doc-item-${doc.id}`}
    >
      <FileText size={18} strokeWidth={2.5} className="mt-0.5 shrink-0" />
      <div className="flex-1 min-w-0">
        <div className="text-sm font-semibold truncate" title={doc.filename}>
          {doc.filename}
        </div>
        <div className="mono text-[11px] text-secondary mt-1 flex gap-3 flex-wrap">
          <span>{formatBytes(doc.size_bytes)}</span>
          <span>·</span>
          <span>{doc.num_chunks} chunks</span>
          {isError && <span className="text-accent">· {doc.error || "error"}</span>}
        </div>
      </div>
      <button
        onClick={() => onDelete(doc.id)}
        className="opacity-0 group-hover:opacity-100 border border-ink p-1.5 bg-card btn-invert"
        data-testid={`doc-delete-${doc.id}`}
        title="Delete"
      >
        <Trash2 size={14} strokeWidth={2.5} />
      </button>
    </li>
  );
}

export default function LibraryList({ items, totalDocs, readyCount, onDelete }) {
  return (
    <div>
      <div className="heading text-xs uppercase tracking-[0.25em] text-secondary mb-3 flex items-center justify-between">
        <span>/// Library</span>
        <span className="mono text-ink" data-testid="doc-count">
          {readyCount.toString().padStart(2, "0")}
        </span>
      </div>

      {totalDocs === 0 && (
        <div className="border border-dashed border-ink p-4 bg-card">
          <div className="mono text-[11px] text-secondary">
            NO DOCUMENTS. UPLOAD TO BUILD INDEX.
          </div>
        </div>
      )}

      <ul className="border-t border-ink" data-testid="document-list">
        {items.map((doc) => (
          <LibraryRow key={doc.id} doc={doc} onDelete={onDelete} />
        ))}
      </ul>
    </div>
  );
}
