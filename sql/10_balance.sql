-- 수납 원금 합계로 잔액 다시 계산 -> 원장 잔액과 다른 대출
USE capital_ledger;
SET @as_of = DATE('2026-12-18');

SELECT
    c.loan_id,
    c.principal,
    COALESCE(SUM(r.principal_paid), 0)                     AS total_paid,
    c.principal - COALESCE(SUM(r.principal_paid), 0)       AS calc_balance,
    c.ledger_balance,
    c.ledger_balance
      - (c.principal - COALESCE(SUM(r.principal_paid), 0)) AS diff
FROM loan_contract c
LEFT JOIN repayment r            -- 수납이 한 건도 없는 대출도 포함
       ON r.loan_id = c.loan_id
      AND r.paid_date <= @as_of
GROUP BY c.loan_id
HAVING diff <> 0
ORDER BY c.loan_id;
