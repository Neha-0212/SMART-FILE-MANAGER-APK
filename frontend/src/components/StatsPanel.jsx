import React from "react";
import { Database, Cpu, Layers, Zap } from "lucide-react";

export default function StatsPanel({ stats }) {
  const items = [
    { icon: Database, label: "DOCS", value: stats?.num_documents ?? 0 },
    { icon: Layers, label: "CHUNKS", value: stats?.num_chunks ?? 0 },
    { icon: Cpu, label: "DIM", value: stats?.embed_dim ?? 384 },
    {
      icon: Zap,
      label: "STATE",
      value: stats?.ready ? "LIVE" : "IDLE",
    },
  ];

  return (
    <div
      className="border-2 border-ink bg-card p-5 shadow-brut"
      data-testid="stats-panel"
    >
      <div className="heading text-xs uppercase tracking-[0.25em] text-secondary mb-3">
        /// System
      </div>
      <div className="grid grid-cols-2 gap-x-4 gap-y-4">
        {items.map((it) => (
          <div key={it.label} className="flex flex-col">
            <div className="mono text-[10px] text-secondary tracking-widest flex items-center gap-1.5">
              <it.icon size={11} strokeWidth={2.5} /> {it.label}
            </div>
            <div className="mono text-xl font-bold mt-1">{it.value}</div>
          </div>
        ))}
      </div>
      <div className="mt-4 pt-4 border-t border-ink">
        <div className="mono text-[10px] text-secondary leading-relaxed break-all">
          embed · {stats?.embed_model?.split("/").pop() || "—"}
        </div>
        <div className="mono text-[10px] text-secondary leading-relaxed break-all mt-1">
          rerank · {stats?.rerank_model?.split("/").pop() || "—"}
        </div>
      </div>
    </div>
  );
}
