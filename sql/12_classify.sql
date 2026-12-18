-- 연체일수로 건전성 분류 (단순 기준)
-- 정상 30일 미만 / 요주의 30~89일 / 고정이하 90일 이상
USE capital_ledger;
SET @as_of = DATE('2026-12-18');

WITH paid AS (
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
)
SELECT
    c.loan_id,
    c.product_type,
    COALESCE(o.overdue_days, 0) AS overdue_days,
    CASE
        WHEN o.overdue_days IS NULL OR o.overdue_days < 30 THEN '정상'
        WHEN o.overdue_days < 90                           THEN '요주의'
        ELSE                                                    '고정이하'
    END AS grade
FROM loan_contract c
LEFT JOIN overdue o ON o.loan_id = c.loan_id
ORDER BY overdue_days DESC, c.loan_id;
