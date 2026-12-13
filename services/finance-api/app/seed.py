from datetime import date
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models import Account, Budget, FiscalPeriod
from app.posting_engine import post_journal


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

        # 2. Periode Fiskal
        for pcode, st in [("2026-10", "LOCKED"), ("2026-11", "OPEN"), ("2026-12", "OPEN")]:
            if not db.query(FiscalPeriod).filter_by(period_code=pcode).first():
                db.add(FiscalPeriod(period_code=pcode, status=st))

        # 3. Anggaran per Cost Center (bersih 0 committed & realized sebelum transaksi)
        budgets = [
            ("CC-SCM", 2026, 250000000, 0, 0),
            ("CC-OPS", 2026, 180000000, 0, 0),
            ("CC-SALES", 2026, 90000000, 0, 0),
            ("CC-HR", 2026, 60000000, 0, 0),
        ]
        for cc, yr, alloc, comm, real in budgets:
            if not db.query(Budget).filter_by(cost_center_code=cc, fiscal_year=yr).first():
                db.add(Budget(
                    cost_center_code=cc, fiscal_year=yr,
                    allocated_amount=alloc, committed_amount=comm, realized_amount=real,
                ))
        db.flush()

        # 4. Jurnal Saldo Awal (Opening Balance: Kas Rp500jt + Persediaan awal SCM Rp275,75jt)
        post_journal(
            db,
            entry_date=date(2026, 11, 1),
            source_type="OPENING",
            source_id="OB-2026-11",
            rule_code="OB-INIT",
            description="Saldo awal kas dan persediaan gudang PT TelkoNusa Digital",
            lines=[("1100", 500000000, 0), ("1300", 275750000, 0), ("3100", 0, 775750000)],
        )

        db.commit()
        print("[finance-api] Seed completed successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_finance()
