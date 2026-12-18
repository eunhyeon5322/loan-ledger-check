"""테스트 데이터 생성: sql/02_seed.sql, expected_mismatches.md

대출 24건(시나리오별 상환 패턴) + 원장 오류 4건 주입.
"""
from datetime import date
from pathlib import Path

AS_OF = date(2026, 12, 18)  # 기준일


def add_months(d: date, n: int) -> date:
    y, m = divmod(d.month - 1 + n, 12)
    return date(d.year + y, m + 1, d.day)


# (loan_id, customer_id, product, principal, rate, term, start_date, 상환 시나리오)
LOANS = [
    (1, 1001, "AUTO_LOAN", 24_000_000, 6.90, 36, date(2026, 1, 10), "normal"),
    (2, 1002, "AUTO_LOAN", 18_000_000, 7.50, 24, date(2026, 2, 5), "normal"),
    (3, 1003, "CREDIT", 6_000_000, 11.90, 12, date(2026, 3, 15), "normal"),
    (4, 1004, "AUTO_LOAN", 30_000_000, 6.50, 36, date(2026, 4, 25), "normal"),
    (5, 1005, "CREDIT", 3_600_000, 13.50, 12, date(2026, 5, 10), "normal"),
    (6, 1006, "AUTO_LOAN", 21_600_000, 7.20, 24, date(2026, 6, 5), "normal"),
    (7, 1007, "AUTO_LOAN", 15_000_000, 7.90, 24, date(2026, 7, 15), "normal"),
    (8, 1008, "CREDIT", 4_800_000, 12.50, 12, date(2026, 8, 25), "normal"),
    (9, 1009, "AUTO_LOAN", 27_000_000, 6.80, 36, date(2026, 2, 10), "late_paid"),
    (10, 1010, "CREDIT", 7_200_000, 11.50, 12, date(2026, 4, 5), "late_paid"),
    (11, 1011, "AUTO_LOAN", 19_200_000, 7.40, 24, date(2026, 3, 10), "overdue_1"),
    (12, 1012, "CREDIT", 6_000_000, 12.90, 12, date(2026, 5, 15), "overdue_1"),
    (13, 1013, "AUTO_LOAN", 22_800_000, 7.10, 24, date(2026, 3, 10), "overdue_2"),
    (14, 1014, "CREDIT", 4_800_000, 13.90, 12, date(2026, 6, 5), "overdue_2"),
    (15, 1015, "AUTO_LOAN", 25_200_000, 7.60, 36, date(2026, 2, 10), "overdue_4"),
    (16, 1016, "CREDIT", 6_000_000, 14.50, 12, date(2026, 4, 15), "overdue_4"),
    (17, 1017, "AUTO_LOAN", 16_800_000, 7.30, 24, date(2026, 5, 10), "partial"),
    (18, 1018, "CREDIT", 3_600_000, 12.00, 12, date(2026, 7, 5), "partial"),
    (19, 1019, "CREDIT", 2_400_000, 11.00, 12, date(2026, 1, 15), "prepaid"),
    (20, 1020, "AUTO_LOAN", 12_000_000, 7.00, 12, date(2025, 12, 5), "normal"),
    (21, 1021, "AUTO_LOAN", 20_400_000, 7.20, 24, date(2026, 1, 25), "normal"),
    (22, 1022, "CREDIT", 5_400_000, 12.40, 12, date(2026, 6, 15), "normal"),
    (23, 1023, "AUTO_LOAN", 28_800_000, 6.90, 36, date(2026, 8, 10), "normal"),
    (24, 1024, "CREDIT", 4_200_000, 13.00, 12, date(2026, 9, 5), "overdue_1"),
]

# 원장 오류 주입: loan_id → (유형, 설명)
INJECTED = {
    2: ("balance_missing", "마지막 수납의 원금이 원장 잔액에 반영되지 않음 (잔액이 실제보다 큼)"),
    7: ("balance_double", "한 회차 원금이 원장 잔액에서 두 번 차감됨 (잔액이 실제보다 작음)"),
    13: ("status_stale", "연체 중인데 원장 상태가 NORMAL로 남아 있음"),
    19: ("closed_with_balance", "모두 상환했는데 원장 상태가 NORMAL, 잔액 10,000원 남아 있음"),
}


def build():
    contracts, schedules, payments, answers = [], [], [], []
    for loan_id, cust, product, principal, rate, term, start, scenario in LOANS:
        base = principal // term
        balance = principal
        rows = []
        for n in range(1, term + 1):
            p_due = base if n < term else principal - base * (term - 1)
            i_due = round(balance * rate / 100 / 12)
            due = add_months(start, n)
            rows.append((n, due, p_due, i_due))
            balance -= p_due
        schedules += [(loan_id, *r) for r in rows]

        due_rows = [r for r in rows if r[1] <= AS_OF]
        unpaid = {"overdue_1": 1, "overdue_2": 2, "overdue_4": 4}.get(scenario, 0)
        pays = []
        if scenario == "prepaid":
            # 6회차 기일에 중도상환: 잔여 회차 원금을 같은 날 일괄 수납
            for n, due, p, i in rows[:5]:
                pays.append((n, due, p, i))
            prepay_date = rows[5][1]
            for k, (n, _, p, i) in enumerate(rows[5:]):
                pays.append((n, prepay_date, p, i if k == 0 else 0))
        else:
            for idx, (n, due, p, i) in enumerate(due_rows):
                if idx >= len(due_rows) - unpaid:
                    continue
                paid_date = due
                if scenario == "late_paid" and idx in (2, 4):
                    paid_date = date.fromordinal(due.toordinal() + 7)
                if scenario == "partial" and idx == len(due_rows) - 1:
                    pays.append((n, paid_date, p // 2, i))
                    continue
                pays.append((n, paid_date, p, i))
        payments += [(loan_id, *x) for x in pays]

        true_balance = principal - sum(x[2] for x in pays)
        overdue = scenario.startswith("overdue") or scenario == "partial"
        true_status = "CLOSED" if true_balance == 0 else ("OVERDUE" if overdue else "NORMAL")

        led_balance, led_status = true_balance, true_status
        if loan_id in INJECTED:
            kind, desc = INJECTED[loan_id]
            if kind == "balance_missing":
                led_balance = true_balance + pays[-1][2]
            elif kind == "balance_double":
                led_balance = true_balance - pays[-1][2]
            elif kind == "status_stale":
                led_status = "NORMAL"
            elif kind == "closed_with_balance":
                led_balance, led_status = 10_000, "NORMAL"
            answers.append((loan_id, kind, desc, true_balance, led_balance, true_status, led_status))

        contracts.append((loan_id, cust, product, principal, rate, term, start,
                          led_balance, led_status))
    return contracts, schedules, payments, answers


def main():
    root = Path(__file__).resolve().parent.parent
    contracts, schedules, payments, answers = build()
    out = ["-- 자동 생성: tools/generate_seed.py (기준일 %s)" % AS_OF,
           "USE capital_ledger;", ""]
    out.append("INSERT INTO loan_contract VALUES")
    out.append(",\n".join(
        f"({c[0]}, {c[1]}, '{c[2]}', {c[3]}, {c[4]:.2f}, {c[5]}, '{c[6]}', {c[7]}, '{c[8]}', '{AS_OF} 06:00:00')"
        for c in contracts) + ";\n")
    out.append("INSERT INTO repayment_schedule VALUES")
    out.append(",\n".join(f"({s[0]}, {s[1]}, '{s[2]}', {s[3]}, {s[4]})" for s in schedules) + ";\n")
    out.append("INSERT INTO repayment (loan_id, installment_no, paid_date, principal_paid, interest_paid) VALUES")
    out.append(",\n".join(f"({p[0]}, {p[1]}, '{p[2]}', {p[3]}, {p[4]})" for p in payments) + ";\n")
    (root / "sql" / "02_seed.sql").write_text("\n".join(out), encoding="utf-8")

    md = ["# 일부러 넣은 원장 오류", "",
          f"기준일 {AS_OF}. `sql/13_reconcile.sql` 결과가 아래 {len(answers)}건과 같아야 함", "",
          "| loan_id | 종류 | 설명 | 실제 잔액 | 원장 잔액 | 실제 상태 | 원장 상태 |",
          "|---|---|---|---|---|---|---|"]
    for a in answers:
        md.append(f"| {a[0]} | {a[1]} | {a[2]} | {a[3]:,} | {a[4]:,} | {a[5]} | {a[6]} |")
    (root / "expected_mismatches.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"contracts={len(contracts)} schedules={len(schedules)} payments={len(payments)} injected={len(answers)}")


if __name__ == "__main__":
    main()
