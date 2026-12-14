"use client";

import React from "react";

type Tone = "ok" | "warn" | "bad" | "info" | "neutral";

const TONE_MAP: Record<string, { tone: Tone; label?: string }> = {
  PAID: { tone: "ok", label: "Paid" },
  POSTED: { tone: "ok", label: "Posted" },
  MATCHED: { tone: "ok", label: "Matched" },
  APPROVED: { tone: "ok", label: "Approved" },
  DRAFT: { tone: "neutral", label: "Draft" },
  ISSUED: { tone: "info", label: "Issued" },
  OPEN: { tone: "info", label: "Open" },
  UNPAID: { tone: "warn", label: "Unpaid" },
  PENDING: { tone: "warn", label: "Pending" },
  PARTIAL: { tone: "warn", label: "Partial" },
  PARTIALLY_PAID: { tone: "warn", label: "Partially Paid" },
  LOCKED: { tone: "bad", label: "Locked" },
  REJECTED: { tone: "bad", label: "Rejected" },
  MISMATCH: { tone: "bad", label: "Mismatch" },
  OVERDUE: { tone: "bad", label: "Overdue" },
  ASSET: { tone: "info", label: "Asset" },
  CONTRA_ASSET: { tone: "neutral", label: "Contra Asset" },
  LIABILITY: { tone: "warn", label: "Liability" },
  EQUITY: { tone: "neutral", label: "Equity" },
  REVENUE: { tone: "ok", label: "Revenue" },
  COGS: { tone: "bad", label: "COGS" },
  EXPENSE: { tone: "bad", label: "Expense" },
};

const STYLES: Record<Tone, string> = {
  ok: "bg-emerald-50 text-emerald-700 ring-emerald-200/80",
  warn: "bg-amber-50 text-amber-700 ring-amber-200/80",
  bad: "bg-rose-50 text-rose-700 ring-rose-200/80",
  info: "bg-sky-50 text-sky-700 ring-sky-200/80",
  neutral: "bg-slate-100 text-slate-600 ring-slate-200/80",
};

const DOTS: Record<Tone, string> = {
  ok: "bg-emerald-500",
  warn: "bg-amber-500",
  bad: "bg-rose-500",
  info: "bg-sky-500",
  neutral: "bg-slate-400",
};

export function StatusPill({
  status,
  customLabel,
}: {
  status: string;
  customLabel?: string;
}) {
  const key = (status || "").toUpperCase();
  const cfg = TONE_MAP[key] || { tone: "neutral" as Tone };
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ring-1 ring-inset whitespace-nowrap ${STYLES[cfg.tone]}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${DOTS[cfg.tone]}`} />
      {customLabel || cfg.label || status}
    </span>
  );
}
