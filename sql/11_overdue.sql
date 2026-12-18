-- 미납 회차, 연체일수 (가장 오래된 미납 기일 기준)
-- 원금만 봄. 이자 미납은 제외
USE capital_ledger;
SET @as_of = DATE('2026-12-18');

WITH paid AS (
    -- 부분 납입이면 회차당 수납이 여러 건이라 먼저 합쳐 둠 (바로 조인하면 행이 늘어남)
    SELECT loan_id, installment_no, SUM(principal_paid) AS principal_paid
    FROM repayment
    WHERE paid_date <= @as_of
    GROUP BY loan_id, installment_no
),
unpaid AS (
    SELECT
        s.loan_id,
        s.installment_no,
        s.due_date,
        s.principal_due - COALESCE(p.principal_paid, 0) AS unpaid_principal
    FROM repayment_schedule s
    LEFT JOIN paid p
           ON p.loan_id = s.loan_id
          AND p.installment_no = s.installment_no
    WHERE s.due_date < @as_of        -- 기일 당일은 연체 아님
      AND s.principal_due > COALESCE(p.principal_paid, 0)
)
SELECT
    loan_id,
    COUNT(*)                        AS unpaid_installments,
    SUM(unpaid_principal)           AS overdue_principal,
    MIN(due_date)                   AS oldest_due_date,
    DATEDIFF(@as_of, MIN(due_date)) AS overdue_days
FROM unpaid
GROUP BY loan_id
ORDER BY overdue_days DESC;
