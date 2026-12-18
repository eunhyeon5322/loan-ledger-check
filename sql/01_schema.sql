-- MySQL 8.0
DROP DATABASE IF EXISTS capital_ledger;
CREATE DATABASE capital_ledger DEFAULT CHARACTER SET utf8mb4;
USE capital_ledger;

-- 대출 계약. ledger_* 는 수납 때마다 업데이트되는 원장 값 (검증 대상)
CREATE TABLE loan_contract (
    loan_id           BIGINT        PRIMARY KEY,
    customer_id       BIGINT        NOT NULL,
    product_type      VARCHAR(20)   NOT NULL,   -- AUTO_LOAN, CREDIT
    principal         DECIMAL(15,0) NOT NULL,
    annual_rate       DECIMAL(5,2)  NOT NULL,
    term_months       INT           NOT NULL,
    start_date        DATE          NOT NULL,
    ledger_balance    DECIMAL(15,0) NOT NULL,
    ledger_status     VARCHAR(20)   NOT NULL,   -- NORMAL, OVERDUE, CLOSED
    ledger_updated_at DATETIME      NOT NULL
);

-- 상환 스케줄 (원금균등분할)
CREATE TABLE repayment_schedule (
    loan_id        BIGINT        NOT NULL,
    installment_no INT           NOT NULL,
    due_date       DATE          NOT NULL,
    principal_due  DECIMAL(15,0) NOT NULL,
    interest_due   DECIMAL(15,0) NOT NULL,
    PRIMARY KEY (loan_id, installment_no),
    FOREIGN KEY (loan_id) REFERENCES loan_contract (loan_id)
);

-- 수납 내역. 부분 납입 때문에 회차당 여러 건 가능
CREATE TABLE repayment (
    repayment_id   BIGINT        PRIMARY KEY AUTO_INCREMENT,
    loan_id        BIGINT        NOT NULL,
    installment_no INT           NOT NULL,
    paid_date      DATE          NOT NULL,
    principal_paid DECIMAL(15,0) NOT NULL,
    interest_paid  DECIMAL(15,0) NOT NULL,
    FOREIGN KEY (loan_id, installment_no) REFERENCES repayment_schedule (loan_id, installment_no),
    INDEX idx_repayment_loan (loan_id, installment_no)
);
