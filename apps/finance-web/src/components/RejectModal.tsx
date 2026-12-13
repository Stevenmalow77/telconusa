"use client";

import React, { useState } from "react";
import { IconX } from "./Icons";

export function RejectModal({
  runId,
  busy,
  onCancel,
  onConfirm,
}: {
  runId: string;
  busy: boolean;
  onCancel: () => void;
  onConfirm: (note: string) => void;
}) {
  const [note, setNote] = useState("");

  function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!note.trim()) return;
    onConfirm(note.trim());
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/45 p-4 backdrop-blur-[2px]">
      <div className="animate-fade-in w-full max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h3 className="font-display text-base font-bold text-slate-900">
              Tolak Payroll {runId}
            </h3>
            <p className="mt-1 text-xs text-slate-500">
              Alasan penolakan akan dikirim langsung ke tim HRM agar dapat direvisi dan diajukan ulang.
            </p>
          </div>
          <button
            type="button"
            onClick={onCancel}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600 cursor-pointer"
          >
            <IconX />
          </button>
        </div>

        <form onSubmit={submit} className="mt-4 space-y-4">
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">
              Catatan / Alasan Penolakan
            </label>
            <textarea
              required
              rows={3}
              autoFocus
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder="Contoh: Nominal lembur periode ini perlu verifikasi ulang dengan rekap absensi."
              className="w-full rounded-xl border border-slate-200 bg-slate-50/70 px-3.5 py-2.5 text-xs text-slate-900 outline-none transition focus:border-[#E11D2E] focus:bg-white focus:ring-3 focus:ring-rose-100"
            />
          </div>

          <div className="flex items-center justify-end gap-2 pt-1">
            <button
              type="button"
              onClick={onCancel}
              className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
            >
              Batal
            </button>
            <button
              type="submit"
              disabled={busy || !note.trim()}
              className="rounded-xl bg-[#E11D2E] px-4 py-2 text-xs font-semibold text-white hover:bg-[#BE123C] disabled:opacity-50 cursor-pointer"
            >
              {busy ? "Mengirim..." : "Konfirmasi Tolak"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
