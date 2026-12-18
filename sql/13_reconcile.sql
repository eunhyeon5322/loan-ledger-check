-- 원장 대사: 잔액 + 상태 비교, 불일치 사유 출력
-- 잔액만 비교하면 잔액은 맞고 연체 반영만 안 된 건을 못 찾아서 상태도 같이 봄
USE capital_ledger;
SET @as_of = DATE('2026-12-18');

WITH balance AS (
    SELECT c.loan_id,
           c.principal - COALESCE(SUM(r.principal_paid), 0) AS calc_balance
    FROM loan_contract c
    LEFT JOIN repayment r
           ON r.loan_id = c.loan_id
          AND r.paid_date <= @as_of
    GROUP BY c.loan_id
),
paid AS (
    SELECT loan_id, installment_no, SUM(principal_paid) AS principal_paid
    FROM repayment
    WHERE paid_date <= @as_of
    GROUP BY loan_id, installment_no
),
overdue AS (
    SELECT s.loan_id, DATEDIFF(@as_of, MIN(s.due_date)) AS overdue_days
    FROM repayment_schedule s
    LEFT JOIN paid p
           ON p.loan_id = s.loan_id
          AND p.installment_no = s.installment_no
    WHERE s.due_date < @as_of
      AND s.principal_due > COALESCE(p.principal_paid, 0)
    GROUP BY s.loan_id
),
calc AS (
    SELECT
        c.loan_id,
        c.ledger_balance,
        b.calc_balance,
        c.ledger_status,
        CASE
            WHEN b.calc_balance = 0         THEN 'CLOSED'
            WHEN o.overdue_days IS NOT NULL THEN 'OVERDUE'
            ELSE                                 'NORMAL'
        END AS calc_status
    FROM loan_contract c
    JOIN balance b      ON b.loan_id = c.loan_id
    LEFT JOIN overdue o ON o.loan_id = c.loan_id
)
SELECT
    loan_id,
    ledger_balance, calc_balance,
    ledger_status,  calc_status,
    CONCAT_WS(' / ',
        IF(ledger_balance <> calc_balance, '잔액 불일치', NULL),
        IF(ledger_status  <> calc_status,  '상태 불일치', NULL)
    ) AS reason
FROM calc
WHERE ledger_balance <> calc_balance
   OR ledger_status  <> calc_status
ORDER BY loan_id;
