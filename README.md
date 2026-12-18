# loan-ledger-check

대출 원장에 저장된 잔액과 상태가 실제 수납 내역과 맞는지 확인하는 SQL

## Background

- 여신/채권 시스템은 수납 때마다 원장 잔액과 상태를 갱신하고 화면과 보고서는 이 값을 그대로 사용
- 갱신 누락이나 중복 반영이 생기면 원장 값이 틀어지고 연체 상태가 틀리면 건전성 분류까지 영향
- 원장 값을 스케줄과 수납 내역으로 재계산해서 비교

## Schema

- `loan_contract` : 대출 계약 (원장 잔액 `ledger_balance` / 원장 상태 `ledger_status` 포함)
- `repayment_schedule` : 회차별 상환 계획 (원금균등)
- `repayment` : 실제 수납 내역 (부분 납입이 있어 회차당 여러 건 가능)

금액은 `DECIMAL(15,0)` (원 단위)

## Queries

| File | Description |
|---|---|
| `10_balance.sql` | 수납 원금 합계로 잔액 재계산 후 원장 잔액과 차이 나는 대출 조회 |
| `11_overdue.sql` | 미납 회차와 연체일수 (가장 오래된 미납 기일 기준) |
| `12_classify.sql` | 연체일수 기준 정상 / 요주의 / 고정이하 분류 |
| `13_reconcile.sql` | 잔액과 상태를 함께 비교해 불일치 건과 사유 출력 |

## Test Data

`tools/generate_seed.py`로 대출 24건 생성 + 원장 오류 4건 주입 (기준일 2026-12-18)

- 정상 납부 12건 (만기 완납 1건 포함)
- 지연 납부 후 정상화 2건
- 미납 7건 (1회차 3건 / 2회차 2건 / 4회차 2건)
- 부분 납입 2건
- 중도상환 1건

| loan_id | 오류 |
|---|---|
| 2 | 수납 원금이 원장 잔액에 반영 안 됨 |
| 7 | 원금 이중 차감 |
| 13 | 연체 중인데 상태가 NORMAL |
| 19 | 완납했는데 잔액이 남아 있고 상태도 NORMAL |

## Result

- `10_balance.sql` : 3건 (2, 7, 19)
- `13_reconcile.sql` : 4건 (2, 7, 13, 19)

13번은 잔액은 맞고 상태만 틀린 경우라 잔액 비교로는 안 잡힘 → 대사 조건에 연체 여부 추가

## Run

MySQL 8.0 (CTE 사용)

```bash
python tools/generate_seed.py
mysql -uroot -p < sql/01_schema.sql
mysql -uroot -p < sql/02_seed.sql
mysql -uroot -p < sql/13_reconcile.sql
```

## Limitations

- 이자 미납과 연체이자는 다루지 않음
- 수납금 충당 순서(비용 → 이자 → 원금)는 단순화
- 건전성 분류는 연체일수만 보는 단순 기준
