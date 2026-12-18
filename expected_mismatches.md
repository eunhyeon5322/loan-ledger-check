# 일부러 넣은 원장 오류

기준일 2026-12-18. `sql/13_reconcile.sql` 결과가 아래 4건과 같아야 함

| loan_id | 종류 | 설명 | 실제 잔액 | 원장 잔액 | 실제 상태 | 원장 상태 |
|---|---|---|---|---|---|---|
| 2 | balance_missing | 마지막 수납의 원금이 원장 잔액에 반영되지 않음 (잔액이 실제보다 큼) | 10,500,000 | 11,250,000 | NORMAL | NORMAL |
| 7 | balance_double | 한 회차 원금이 원장 잔액에서 두 번 차감됨 (잔액이 실제보다 작음) | 11,875,000 | 11,250,000 | NORMAL | NORMAL |
| 13 | status_stale | 연체 중인데 원장 상태가 NORMAL로 남아 있음 | 16,150,000 | 16,150,000 | OVERDUE | NORMAL |
| 19 | closed_with_balance | 모두 상환했는데 원장 상태가 NORMAL, 잔액 10,000원 남아 있음 | 0 | 10,000 | CLOSED | NORMAL |
