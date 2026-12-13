"use client";

import React from "react";
import { IconAlert, IconCheck, IconX } from "./Icons";

export type ToastItem = {
  id: number;
  tone: "success" | "error" | "info";
  text: string;
};

export function ToastStack({
  items,
  onDismiss,
}: {
  items: ToastItem[];
  onDismiss: (id: number) => void;
}) {
  if (items.length === 0) return null;
  return (
    <div className="fixed bottom-5 right-5 z-50 flex max-w-md flex-col gap-2">
      {items.map((t) => {
        const cls =
          t.tone === "success"
            ? "border-emerald-200 bg-white text-slate-800 shadow-lg shadow-emerald-950/5"
            : t.tone === "error"
              ? "border-rose-200 bg-white text-slate-800 shadow-lg shadow-rose-950/5"
              : "border-slate-200 bg-white text-slate-800 shadow-lg shadow-slate-950/5";
        const iconWrap =
          t.tone === "success"
            ? "bg-emerald-50 text-emerald-600"
            : t.tone === "error"
              ? "bg-rose-50 text-rose-600"
              : "bg-sky-50 text-sky-600";
        return (
          <div
            key={t.id}
            className={`animate-fade-in flex items-start gap-3 rounded-2xl border p-3.5 text-xs ${cls}`}
          >
            <span className={`mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-lg ${iconWrap}`}>
              {t.tone === "success" ? <IconCheck className="h-3.5 w-3.5" /> : <IconAlert className="h-3.5 w-3.5" />}
            </span>
            <p className="flex-1 leading-relaxed font-medium text-slate-700">{t.text}</p>
            <button
              type="button"
              onClick={() => onDismiss(t.id)}
              className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600 cursor-pointer"
              aria-label="Tutup notifikasi"
            >
              <IconX className="h-3.5 w-3.5" />
            </button>
          </div>
        );
      })}
    </div>
  );
}
