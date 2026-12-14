from datetime import date, datetime
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models import (
    Account,
    Budget,
    FiscalPeriod,
    Invoice,
    JournalEntry,
    Payment,
    VendorBill,
)
from app.posting_engine import post_journal


def _post(
    db: Session,
    *,
    entry_date: date,
    source_type: str,
    source_id: str,
    rule_code: str,
    description: str,
    lines: list[tuple[str, int, int]],
    business_line: str | None = None,
    hour: int = 9,
    minute: int = 0,
) -> JournalEntry:
    entry = post_journal(
        db,
        entry_date=entry_date,
        source_type=source_type,
        source_id=source_id,
        rule_code=rule_code,
        description=description[:200],
        lines=lines,
        business_line=business_line,
    )
    entry.created_at = datetime(entry_date.year, entry_date.month, entry_date.day, hour, minute % 60, 0)
    return entry


def seed_finance() -> None:
    db: Session = SessionLocal()
    try:
        # 1. 28 Bagan Akun Lengkap (Tabel 2.21 Proposal Finance)
        accounts = [
            ("1100", "Kas dan bank", "ASSET", "DEBIT"),
            ("1200", "Piutang usaha", "ASSET", "DEBIT"),
            ("1210", "Cadangan kerugian piutang", "CONTRA_ASSET", "CREDIT"),
            ("1300", "Persediaan", "ASSET", "DEBIT"),
            ("1400", "PPN masukan", "ASSET", "DEBIT"),
            ("1500", "Aset ONT di pelanggan", "ASSET", "DEBIT"),
            ("1510", "Akumulasi penyusutan ONT", "CONTRA_ASSET", "CREDIT"),
            ("2100", "Utang usaha", "LIABILITY", "CREDIT"),
            ("2110", "Utang gaji", "LIABILITY", "CREDIT"),
            ("2200", "PPN keluaran", "LIABILITY", "CREDIT"),
            ("2300", "Utang PPh 21", "LIABILITY", "CREDIT"),
            ("2310", "Utang PPh 23", "LIABILITY", "CREDIT"),
            ("2400", "Utang BPJS", "LIABILITY", "CREDIT"),
            ("2500", "Pendapatan diterima di muka", "LIABILITY", "CREDIT"),
            ("2600", "Utang komisi", "LIABILITY", "CREDIT"),
            ("2700", "Barang diterima belum ditagih (GRNI)", "LIABILITY", "CREDIT"),
            ("3100", "Modal disetor", "EQUITY", "CREDIT"),
            ("3200", "Saldo laba", "EQUITY", "CREDIT"),
            ("4100", "Pendapatan langganan", "REVENUE", "CREDIT"),
            ("4200", "Pendapatan instalasi", "REVENUE", "CREDIT"),
            ("4300", "Penjualan perangkat", "REVENUE", "CREDIT"),
            ("5100", "Harga pokok perangkat", "COGS", "DEBIT"),
            ("6100", "Beban gaji", "EXPENSE", "DEBIT"),
            ("6110", "Beban BPJS perusahaan", "EXPENSE", "DEBIT"),
            ("6120", "Beban komisi", "EXPENSE", "DEBIT"),
            ("6200", "Beban penyusutan", "EXPENSE", "DEBIT"),
            ("6300", "Beban selisih stok", "EXPENSE", "DEBIT"),
            ("6400", "Beban kerugian piutang", "EXPENSE", "DEBIT"),
        ]
        for code, name, atype, nbal in accounts:
            if not db.query(Account).filter_by(code=code).first():
                db.add(Account(code=code, name=name, account_type=atype, normal_balance=nbal))
        db.flush()

        # 2. 5 Periode Fiskal (dibuat OPEN dulu agar historis dapat diposting, lalu 2026-08..10 di-LOCK)
        period_targets = [
            ("2026-08", "LOCKED"),
            ("2026-09", "LOCKED"),
            ("2026-10", "LOCKED"),
            ("2026-11", "OPEN"),
            ("2026-12", "OPEN"),
        ]
        period_objs: dict[str, FiscalPeriod] = {}
        for pcode, _ in period_targets:
            fp = db.query(FiscalPeriod).filter_by(period_code=pcode).first()
            if not fp:
                fp = FiscalPeriod(period_code=pcode, status="OPEN")
                db.add(fp)
            period_objs[pcode] = fp
        db.flush()

        # 3. Anggaran per Cost Center (2026) selaras dengan realisasi historis Aug-Dec 2026
        budgets = [
            ("CC-SCM", 2026, 250_000_000, 0, 59_500_000),
            ("CC-OPS", 2026, 180_000_000, 0, 83_050_000),
            ("CC-SALES", 2026, 90_000_000, 0, 2_390_000),
            ("CC-HR", 2026, 60_000_000, 0, 7_500_000),
        ]
        for cc, yr, alloc, comm, real in budgets:
            if not db.query(Budget).filter_by(cost_center_code=cc, fiscal_year=yr).first():
                db.add(Budget(
                    cost_center_code=cc,
                    fiscal_year=yr,
                    allocated_amount=alloc,
                    committed_amount=comm,
                    realized_amount=real,
                ))
        db.flush()

        # Guard idempoten: jika data historis 5 bulan sudah pernah di-seed, jangan posting ulang
        # karena periode 2026-08..2026-10 sudah berstatus LOCKED.
        already_seeded = (
            db.query(JournalEntry)
            .filter_by(source_type="OPENING", source_id="OB-2026-08", rule_code="OB-INIT")
            .first()
            is not None
        )
        if not already_seeded:
            # 4. Jurnal Saldo Awal (2026-08-01)
            _post(
                db,
                entry_date=date(2026, 8, 1),
                source_type="OPENING",
                source_id="OB-2026-08",
                rule_code="OB-INIT",
                description="Saldo awal kas dan persediaan gudang PT TelkoNusa Digital",
                lines=[("1100", 500_000_000, 0), ("1300", 275_750_000, 0), ("3100", 0, 775_750_000)],
                hour=8,
                minute=0,
            )

            # 5. Data Historis Invoice & Pembayaran AR (Aug-Dec 2026)
            # Nomor order ORD-2026-000081..000103 (< ORD-2026-000123 milik CRM) & tidak memakai CUS-000456
            # Tuple: (seq, order_no, cust_code, cust_name, line, subtotal, monthly_price,
            #         referral, status, inv_date, pay_date, paid_amount, rev_date, bank_ref)
            ar_specs = [
                # --- Agustus 2026 (4 PAID -> Rev Rp35.550.000, Com Rp790.000) ---
                (1, "ORD-2026-000081", "CUS-000401", "PT Garuda Media", "B2B", 12_500_000, 7_500_000,
                 "REF-EMP0017", "PAID", date(2026, 8, 4), date(2026, 8, 6), None, date(2026, 8, 8), "BCA-VA-26080601"),
                (2, "ORD-2026-000082", "CUS-000402", "PT Sentosa Logistics", "B2B", 15_000_000, 15_000_000,
                 None, "PAID", date(2026, 8, 9), date(2026, 8, 11), None, date(2026, 8, 12), "MANDIRI-26081102"),
                (3, "ORD-2026-000083", "CUS-000403", "Budi Hartono", "HOME", 550_000, 400_000,
                 "REF-EMP0047", "PAID", date(2026, 8, 15), date(2026, 8, 16), None, date(2026, 8, 18), "BRI-VA-26081603"),
                (4, "ORD-2026-000084", "CUS-000404", "PT Mega Finansial", "B2B", 7_500_000, 7_500_000,
                 None, "PAID", date(2026, 8, 21), date(2026, 8, 24), None, date(2026, 8, 25), "BNI-VA-26082404"),

                # --- September 2026 (5 PAID -> Rev Rp43.250.000, Com Rp810.000) ---
                (5, "ORD-2026-000085", "CUS-000401", "PT Garuda Media", "B2B", 7_500_000, 7_500_000,
                 None, "PAID", date(2026, 9, 3), date(2026, 9, 5), None, date(2026, 9, 6), "BCA-VA-26090505"),
                (6, "ORD-2026-000086", "CUS-000405", "PT Prima Energi", "B2B", 15_000_000, 15_000_000,
                 None, "PAID", date(2026, 9, 7), date(2026, 9, 9), None, date(2026, 9, 10), "MANDIRI-26090906"),
                (7, "ORD-2026-000087", "CUS-000406", "PT Nusa Karya", "B2B", 12_500_000, 7_500_000,
                 "REF-EMP0047", "PAID", date(2026, 9, 14), date(2026, 9, 16), None, date(2026, 9, 18), "BCA-VA-26091607"),
                (8, "ORD-2026-000088", "CUS-000407", "Dewi Lestari", "HOME", 750_000, 600_000,
                 "REF-EMP0017", "PAID", date(2026, 9, 19), date(2026, 9, 21), None, date(2026, 9, 22), "BRI-VA-26092108"),
                (9, "ORD-2026-000089", "CUS-000404", "PT Mega Finansial", "B2B", 7_500_000, 7_500_000,
                 None, "PAID", date(2026, 9, 24), date(2026, 9, 26), None, date(2026, 9, 27), "BNI-VA-26092609"),

                # --- Oktober 2026 (6 PAID -> Rev Rp50.550.000, Com Rp790.000) ---
                (10, "ORD-2026-000090", "CUS-000401", "PT Garuda Media", "B2B", 7_500_000, 7_500_000,
                 None, "PAID", date(2026, 10, 2), date(2026, 10, 4), None, date(2026, 10, 5), "BCA-VA-26100410"),
                (11, "ORD-2026-000091", "CUS-000402", "PT Sentosa Logistics", "B2B", 15_000_000, 15_000_000,
                 None, "PAID", date(2026, 10, 6), date(2026, 10, 8), None, date(2026, 10, 9), "MANDIRI-26100811"),
                (12, "ORD-2026-000092", "CUS-000406", "PT Nusa Karya", "B2B", 7_500_000, 7_500_000,
                 None, "PAID", date(2026, 10, 11), date(2026, 10, 13), None, date(2026, 10, 14), "BCA-VA-26101312"),
                (13, "ORD-2026-000093", "CUS-000408", "PT Samudera Teknologi", "B2B", 12_500_000, 7_500_000,
                 "REF-EMP0047", "PAID", date(2026, 10, 15), date(2026, 10, 17), None, date(2026, 10, 19), "BNI-VA-26101713"),
                (14, "ORD-2026-000094", "CUS-000409", "Rina Kusuma", "HOME", 550_000, 400_000,
                 "REF-EMP0017", "PAID", date(2026, 10, 20), date(2026, 10, 22), None, date(2026, 10, 23), "BRI-VA-26102214"),
                (15, "ORD-2026-000095", "CUS-000404", "PT Mega Finansial", "B2B", 7_500_000, 7_500_000,
                 None, "PAID", date(2026, 10, 25), date(2026, 10, 27), None, date(2026, 10, 28), "BNI-VA-26102715"),

                # --- November 2026 (4 PAID -> Rev Rp37.500.000, plus 1 PARTIALLY_PAID Rp400rb/Rp832.5rb) ---
                (16, "ORD-2026-000096", "CUS-000401", "PT Garuda Media", "B2B", 7_500_000, 7_500_000,
                 None, "PAID", date(2026, 11, 3), date(2026, 11, 5), None, date(2026, 11, 6), "BCA-VA-26110516"),
                (17, "ORD-2026-000097", "CUS-000405", "PT Prima Energi", "B2B", 15_000_000, 15_000_000,
                 None, "PAID", date(2026, 11, 7), date(2026, 11, 9), None, date(2026, 11, 10), "MANDIRI-26110917"),
                (18, "ORD-2026-000098", "CUS-000406", "PT Nusa Karya", "B2B", 7_500_000, 7_500_000,
                 None, "PAID", date(2026, 11, 12), date(2026, 11, 14), None, date(2026, 11, 15), "BCA-VA-26111418"),
                (19, "ORD-2026-000099", "CUS-000408", "PT Samudera Teknologi", "B2B", 7_500_000, 7_500_000,
                 None, "PAID", date(2026, 11, 17), date(2026, 11, 19), None, date(2026, 11, 20), "BNI-VA-26111919"),
                (20, "ORD-2026-000100", "CUS-000417", "Hendra Gunawan", "HOME", 750_000, 600_000,
                 "REF-EMP0047", "PARTIALLY_PAID", date(2026, 11, 22), date(2026, 11, 24), 400_000, None, "BRI-VA-26112420"),

                # --- Desember 2026 (1 PAID -> Rev Rp7.500.000, 1 ISSUED Rp16.650.000, 1 DRAFT Rp610.500) ---
                (21, "ORD-2026-000101", "CUS-000401", "PT Garuda Media", "B2B", 7_500_000, 7_500_000,
                 None, "PAID", date(2026, 12, 3), date(2026, 12, 4), None, date(2026, 12, 5), "BCA-VA-26120421"),
                (22, "ORD-2026-000102", "CUS-000411", "PT Sinar Cakrawala", "B2B", 15_000_000, 15_000_000,
                 None, "ISSUED", date(2026, 12, 7), None, 0, None, None),
                (23, "ORD-2026-000103", "CUS-000418", "CV Karya Mandiri", "HOME", 550_000, 400_000,
                 "REF-EMP0047", "DRAFT", date(2026, 12, 11), None, 0, None, None),
            ]

            pmt_seq = 0
            for (
                seq, order_no, cust_code, cust_name, b_line, subtotal, monthly_price,
                referral_code, status, inv_date, pay_date, paid_amt, rev_date, bank_ref,
            ) in ar_specs:
                inv_no = f"INV-2026-{seq:06d}"
                va_no = f"8808{seq:09d}"
                tax_amount = round(subtotal * 0.11)
                total = subtotal + tax_amount
                actual_paid = total if status == "PAID" else int(paid_amt or 0)

                if not db.query(Invoice).filter_by(invoice_no=inv_no).first():
                    db.add(Invoice(
                        invoice_no=inv_no,
                        order_no=order_no,
                        subscription_code=f"SUB-HIST-{seq:02d}",
                        customer_code=cust_code,
                        customer_name=cust_name,
                        business_line=b_line,
                        billing_period=inv_date.strftime("%Y-%m"),
                        subtotal=subtotal,
                        discount=0,
                        tax_amount=tax_amount,
                        total=total,
                        paid_amount=actual_paid,
                        virtual_account=va_no,
                        referral_code=referral_code,
                        monthly_price=monthly_price,
                        status=status,
                        created_at=datetime(inv_date.year, inv_date.month, inv_date.day, 9, seq % 60, 0),
                    ))
                    db.flush()

                if status in ("ISSUED", "PARTIALLY_PAID", "PAID"):
                    _post(
                        db,
                        entry_date=inv_date,
                        source_type="INVOICE",
                        source_id=inv_no,
                        rule_code="AR-INV",
                        description=f"Tagihan pelanggan {order_no} ({cust_name})",
                        lines=[("1200", total, 0), ("2500", 0, subtotal), ("2200", 0, tax_amount)],
                        business_line=b_line,
                        hour=10,
                        minute=seq,
                    )

                if status in ("PARTIALLY_PAID", "PAID") and pay_date and actual_paid > 0:
                    pmt_seq += 1
                    pmt_no = f"PMT-{pmt_seq:06d}"
                    if not db.query(Payment).filter_by(payment_no=pmt_no).first():
                        db.add(Payment(
                            payment_no=pmt_no,
                            invoice_no=inv_no,
                            amount=actual_paid,
                            bank_reference=bank_ref or f"VA-{seq:06d}",
                            paid_at=datetime(pay_date.year, pay_date.month, pay_date.day, 11, pmt_seq % 60, 0),
                        ))
                        db.flush()
                    _post(
                        db,
                        entry_date=pay_date,
                        source_type="PAYMENT",
                        source_id=pmt_no,
                        rule_code="AR-PAY",
                        description=f"Pembayaran {bank_ref} untuk {inv_no} ({cust_name})",
                        lines=[("1100", actual_paid, 0), ("1200", 0, actual_paid)],
                        business_line=b_line,
                        hour=11,
                        minute=pmt_seq,
                    )

                if status == "PAID" and rev_date:
                    sub_rev = min(monthly_price, subtotal) if monthly_price > 0 else subtotal
                    install_rev = subtotal - sub_rev
                    rev_lines: list[tuple[str, int, int]] = [("2500", subtotal, 0), ("4100", 0, sub_rev)]
                    if install_rev > 0:
                        rev_lines.append(("4200", 0, install_rev))
                    _post(
                        db,
                        entry_date=rev_date,
                        source_type="REVENUE",
                        source_id=inv_no,
                        rule_code="REV-REC",
                        description=f"Pengakuan pendapatan langganan SUB-HIST-{seq:02d} ({b_line})",
                        lines=rev_lines,
                        business_line=b_line,
                        hour=14,
                        minute=seq,
                    )
                    if referral_code and monthly_price > 0:
                        commission = round(monthly_price * 0.10)
                        _post(
                            db,
                            entry_date=pay_date or rev_date,
                            source_type="COMMISSION",
                            source_id=inv_no,
                            rule_code="COM-FIN",
                            description=f"Insentif referral 10% ({referral_code}) untuk {order_no}",
                            lines=[("6120", commission, 0), ("2600", 0, commission)],
                            business_line=b_line,
                            hour=15,
                            minute=seq,
                        )

            # 6. Vendor Bills Historis (TIDAK memakai PO-2026-0001..0099 milik SCM)
            ap_specs = [
                ("PO-2026-0801", "VEN-0001", 14_000_000, date(2026, 8, 12), date(2026, 8, 20), "PAID"),
                ("PO-2026-0901", "VEN-0002", 12_000_000, date(2026, 9, 11), date(2026, 9, 22), "PAID"),
                ("PO-2026-1001", "VEN-0004", 15_000_000, date(2026, 10, 12), date(2026, 10, 21), "PAID"),
                ("PO-2026-1101", "VEN-0001", 10_500_000, date(2026, 11, 11), date(2026, 11, 21), "PAID"),
                ("PO-2026-1201", "VEN-0002", 8_000_000, date(2026, 12, 9), None, "OPEN"),
            ]
            for idx, (po_no, vendor_code, subtotal, gr_date, pay_date, bill_status) in enumerate(ap_specs, start=1):
                bill_no = f"VB-{po_no}"
                tax_amount = round(subtotal * 0.11)
                total = subtotal + tax_amount
                if not db.query(VendorBill).filter_by(bill_no=bill_no).first():
                    db.add(VendorBill(
                        bill_no=bill_no,
                        po_no=po_no,
                        vendor_code=vendor_code,
                        subtotal=subtotal,
                        tax_amount=tax_amount,
                        total=total,
                        match_status="MATCHED",
                        status=bill_status,
                        created_at=datetime(gr_date.year, gr_date.month, gr_date.day, 10, idx, 0),
                    ))
                    db.flush()
                _post(
                    db,
                    entry_date=gr_date,
                    source_type="VENDOR_BILL",
                    source_id=bill_no,
                    rule_code="AP-INV",
                    description=f"Penerimaan barang & pengakuan utang {po_no} ({vendor_code})",
                    lines=[("1300", subtotal, 0), ("1400", tax_amount, 0), ("2100", 0, total)],
                    hour=13,
                    minute=idx,
                )
                if bill_status == "PAID" and pay_date:
                    _post(
                        db,
                        entry_date=pay_date,
                        source_type="VENDOR_PAYMENT",
                        source_id=bill_no,
                        rule_code="AP-PAY",
                        description=f"Pembayaran vendor {vendor_code} untuk {po_no}",
                        lines=[("2100", total, 0), ("1100", 0, total)],
                        hour=16,
                        minute=idx,
                    )

            # 7. Payroll Historis (HANYA 2026-08, 2026-09, 2026-10; JANGAN seed PAY-2026-11 / PAY-2026-12!)
            payroll_specs = [
                ("2026-08", 24_000_000, 2_400_000, 21_840_000, 1_200_000, 3_360_000, date(2026, 8, 26), date(2026, 8, 28), date(2026, 9, 10)),
                ("2026-09", 25_000_000, 2_500_000, 22_750_000, 1_250_000, 3_500_000, date(2026, 9, 25), date(2026, 9, 28), date(2026, 10, 10)),
                ("2026-10", 26_500_000, 2_650_000, 24_115_000, 1_325_000, 3_710_000, date(2026, 10, 26), date(2026, 10, 28), date(2026, 11, 10)),
            ]
            for idx, (period, gross, bpjs_co, net, pph21, bpjs_total, acc_date, pay_date, tax_date) in enumerate(payroll_specs, start=1):
                run_id = f"PAY-{period}"
                _post(
                    db,
                    entry_date=acc_date,
                    source_type="PAYROLL",
                    source_id=run_id,
                    rule_code="PR-ACC",
                    description=f"Beban gaji & BPJS periode {period}",
                    lines=[
                        ("6100", gross, 0),
                        ("6110", bpjs_co, 0),
                        ("2110", 0, net),
                        ("2300", 0, pph21),
                        ("2400", 0, bpjs_total),
                    ],
                    hour=14,
                    minute=idx,
                )
                _post(
                    db,
                    entry_date=pay_date,
                    source_type="PAYROLL",
                    source_id=run_id,
                    rule_code="PR-PAY",
                    description=f"Pembayaran gaji bersih {run_id}",
                    lines=[("2110", net, 0), ("1100", 0, net)],
                    hour=15,
                    minute=idx,
                )
                _post(
                    db,
                    entry_date=tax_date,
                    source_type="TAX_PAYMENT",
                    source_id=f"TAX-{period}",
                    rule_code="TAX-PAY",
                    description=f"Setoran PPh 21 & BPJS masa {period}",
                    lines=[("2300", pph21, 0), ("2400", bpjs_total, 0), ("1100", 0, pph21 + bpjs_total)],
                    hour=11,
                    minute=idx,
                )

            # 8. Pemasangan Aset ONT & Penyusutan Bulanan (2026-08 s/d 2026-11)
            asset_specs = [
                ("2026-08", date(2026, 8, 28), date(2026, 8, 31), 1_400_000, 120_000),
                ("2026-09", date(2026, 9, 27), date(2026, 9, 30), 1_750_000, 165_000),
                ("2026-10", date(2026, 10, 28), date(2026, 10, 31), 2_100_000, 220_000),
                ("2026-11", date(2026, 11, 27), date(2026, 11, 30), 1_750_000, 265_000),
            ]
            for idx, (period, inst_date, dep_date, ont_cost, dep_amt) in enumerate(asset_specs, start=1):
                _post(
                    db,
                    entry_date=inst_date,
                    source_type="ASSET_INSTALL",
                    source_id=f"ONT-{period}",
                    rule_code="INV-ONT",
                    description=f"Kapitalisasi perangkat ONT terpasang periode {period}",
                    lines=[("1500", ont_cost, 0), ("1300", 0, ont_cost)],
                    business_line="HOME",
                    hour=16,
                    minute=idx,
                )
                _post(
                    db,
                    entry_date=dep_date,
                    source_type="DEPRECIATION",
                    source_id=f"DEP-{period}",
                    rule_code="FA-DEP",
                    description=f"Penyusutan bulanan aset ONT pelanggan periode {period}",
                    lines=[("6200", dep_amt, 0), ("1510", 0, dep_amt)],
                    business_line="HOME",
                    hour=17,
                    minute=idx,
                )

            # 9. Kunci periode tutup buku historis (2026-08, 2026-09, 2026-10)
            for pcode, target_status in period_targets:
                period_objs[pcode].status = target_status

        db.commit()
        print("[finance-api] Seed completed successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_finance()
