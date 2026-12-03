CREATE TABLE users (
    id VARCHAR(64) PRIMARY KEY,
    username VARCHAR(64) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(128) NOT NULL,
    role VARCHAR(64) NOT NULL,
    department VARCHAR(64) NOT NULL,
    previous_department VARCHAR(64),
    tenure_months INTEGER NOT NULL DEFAULT 12,
    token_version INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE user_permissions (
    id BIGSERIAL PRIMARY KEY,
    user_id VARCHAR(64) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    permission_key VARCHAR(128) NOT NULL,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    granted_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    revoked_at TIMESTAMP,
    revoked_by VARCHAR(64)
);

CREATE INDEX idx_user_permissions_user_active ON user_permissions(user_id, active);

CREATE TABLE patient_records (
    id BIGSERIAL PRIMARY KEY,
    patient_code VARCHAR(32) NOT NULL UNIQUE,
    full_name VARCHAR(128) NOT NULL,
    diagnosis VARCHAR(255) NOT NULL,
    ward VARCHAR(64) NOT NULL,
    sensitivity_level VARCHAR(32) NOT NULL
);

CREATE TABLE client_transactions (
    id BIGSERIAL PRIMARY KEY,
    tx_code VARCHAR(32) NOT NULL UNIQUE,
    client_name VARCHAR(128) NOT NULL,
    amount_usd NUMERIC(14, 2) NOT NULL,
    account_masked VARCHAR(64) NOT NULL,
    region VARCHAR(64) NOT NULL
);

CREATE TABLE employee_hr_records (
    id BIGSERIAL PRIMARY KEY,
    emp_code VARCHAR(32) NOT NULL UNIQUE,
    full_name VARCHAR(128) NOT NULL,
    salary_band VARCHAR(32) NOT NULL,
    department VARCHAR(64) NOT NULL,
    review_note VARCHAR(255) NOT NULL
);

CREATE TABLE access_audit_logs (
    id BIGSERIAL PRIMARY KEY,
    request_id VARCHAR(64) NOT NULL,
    event_time TIMESTAMP NOT NULL,
    user_id VARCHAR(64) NOT NULL,
    role VARCHAR(64) NOT NULL,
    resource VARCHAR(64) NOT NULL,
    action VARCHAR(32) NOT NULL,
    permission_key VARCHAR(128) NOT NULL,
    ip_location VARCHAR(128) NOT NULL,
    ip_risk_score DOUBLE PRECISION NOT NULL,
    device_trusted BOOLEAN NOT NULL,
    records_requested INTEGER NOT NULL,
    mfa_verified BOOLEAN NOT NULL,
    static_decision VARCHAR(32) NOT NULL,
    ai_decision VARCHAR(32) NOT NULL,
    risk_score DOUBLE PRECISION NOT NULL,
    ml_anomaly_score DOUBLE PRECISION NOT NULL,
    compliance_tags VARCHAR(128) NOT NULL,
    xai_reasons_json TEXT NOT NULL,
    enforcement_mode VARCHAR(32) NOT NULL,
    is_historical_seed BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX idx_audit_logs_time ON access_audit_logs(event_time DESC);
CREATE INDEX idx_audit_logs_user ON access_audit_logs(user_id);

CREATE TABLE revocation_events (
    id BIGSERIAL PRIMARY KEY,
    user_id VARCHAR(64) NOT NULL,
    full_name VARCHAR(128) NOT NULL,
    role VARCHAR(64) NOT NULL,
    revoked_permissions_json TEXT NOT NULL,
    reason TEXT NOT NULL,
    triggered_by VARCHAR(64) NOT NULL,
    compliance_risks VARCHAR(128) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
