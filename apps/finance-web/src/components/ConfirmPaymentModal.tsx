"use client";

import React, { useState } from "react";
import { formatIDR } from "@/lib/auth";
import { IconX } from "./Icons";

export function ConfirmPaymentModal({
  invoice,
  busy,
  onCancel,
  onConfirm,
}: {
  invoice: {
    invoice_no: string;
    order_no: string;
    customer_name: string;
    virtual_account: string;
    total: number;
    paid_amount?: number;
  };
  busy: boolean;
  onCancel: () => void;
  onConfirm: (amount: number, bankReference: string) => void;
}) {
  const paid = Number(invoice.paid_amount || 0);
  const remaining = Math.max(0, Number(invoice.total || 0) - paid);
  const [amount, setAmount] = useState<number>(remaining);
  const [bankRef, setBankRef] = useState<string>(
    `VA-${invoice.virtual_account?.slice(-6) || "BANK"}-${new Date().toISOString().slice(0, 10).replace(/-/g, "")}`
  );

  function submit(e: React.FormEvent) {
    e.preventDefault();
    if (amount <= 0 || !bankRef.trim()) return;
    onConfirm(amount, bankRef.trim());
  }

  const isPartial = amount > 0 && amount < remaining;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/45 p-4 backdrop-blur-[2px]">
      <div className="animate-fade-in w-full max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h3 className="font-display text-base font-bold text-slate-900">
              Konfirmasi Pembayaran {invoice.invoice_no}
            </h3>
            <p className="mt-1 text-xs text-slate-500">
              {invoice.customer_name} · Order <span className="font-mono-num">{invoice.order_no}</span>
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

        <div className="mt-4 grid grid-cols-3 gap-2 rounded-xl border border-[#E6E9F0] bg-[#F7F8FB] p-3 text-xs">
          <div>
            <div className="text-[11px] text-[#8790A2]">Total Tagihan</div>
            <div className="font-mono-num font-bold text-slate-900">{formatIDR(invoice.total)}</div>
          </div>
          <div>
            <div className="text-[11px] text-[#8790A2]">Sudah Dibayar</div>
            <div className="font-mono-num font-bold text-emerald-700">{formatIDR(paid)}</div>
          </div>
          <div>
            <div className="text-[11px] text-[#8790A2]">Sisa Tagihan</div>
            <div className="font-mono-num font-bold text-[#E11D2E]">{formatIDR(remaining)}</div>
          </div>
        </div>

        <form onSubmit={submit} className="mt-4 space-y-4">
          <div>
            <div className="mb-1.5 flex items-center justify-between">
              <label className="text-xs font-semibold text-slate-700">Nominal Diterima (IDR)</label>
              <button
                type="button"
                onClick={() => setAmount(remaining)}
                className="text-[11px] font-semibold text-[#E11D2E] hover:underline cursor-pointer"
              >
                Isi Lunas ({formatIDR(remaining)})
              </button>
            </div>
            <input
              required
              type="number"
              min={1}
              max={remaining}
              value={amount}
              onChange={(e) => setAmount(Number(e.target.value))}
              className="w-full rounded-xl border border-[#D5DBE6] bg-[#F7F8FB] px-3.5 py-2.5 font-mono-num text-sm font-bold text-slate-900 outline-none transition focus:border-[#E11D2E] focus:bg-white focus:ring-3 focus:ring-rose-100"
            />
            {isPartial && (
              <p className="mt-1.5 text-[11px] font-medium text-amber-700">
                Pembayaran sebagian: status invoice menjadi <strong>PARTIALLY_PAID</strong> dan event{" "}
                <code className="font-mono-num">invoice.paid</code> belum dikirim ke CRM hingga lunas.
              </p>
            )}
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">
              Nomor Referensi Bank / VA
            </label>
            <input
              required
              type="text"
              value={bankRef}
              onChange={(e) => setBankRef(e.target.value)}
              placeholder="Contoh: BCA-VA-20261213-001"
              className="w-full rounded-xl border border-[#D5DBE6] bg-[#F7F8FB] px-3.5 py-2.5 font-mono-num text-xs text-slate-900 outline-none transition focus:border-[#E11D2E] focus:bg-white focus:ring-3 focus:ring-rose-100"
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
              disabled={busy || amount <= 0 || !bankRef.trim()}
              className="rounded-xl bg-[#E11D2E] px-4 py-2 text-xs font-semibold text-white hover:bg-[#BE123C] disabled:opacity-50 cursor-pointer"
            >
              {busy ? "Memverifikasi..." : isPartial ? "Catat Bayar Sebagian" : "Konfirmasi Lunas"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
