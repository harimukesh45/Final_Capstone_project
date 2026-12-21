IF DB_ID(N'SecurityOperations') IS NULL
    EXEC(N'CREATE DATABASE SecurityOperations');
GO
USE SecurityOperations;
GO
-- Run once on a fresh database. Never drop existing records.


SET XACT_ABORT ON;
BEGIN TRANSACTION;
CREATE TABLE assets (
    asset_id INT IDENTITY(1,1) PRIMARY KEY,
    name NVARCHAR(100) NOT NULL UNIQUE,
    criticality INT NOT NULL CHECK (criticality BETWEEN 1 AND 4)
);


CREATE TABLE vulnerabilities (
    vulnerability_id INT IDENTITY(1,1) PRIMARY KEY,
    name NVARCHAR(100) NOT NULL UNIQUE,
    severity INT NOT NULL CHECK (severity BETWEEN 1 AND 4)
);


CREATE TABLE findings (
    finding_id INT IDENTITY(1,1) PRIMARY KEY,
    asset_id INT NOT NULL REFERENCES assets(asset_id),
    vulnerability_id INT NOT NULL REFERENCES vulnerabilities(vulnerability_id),
    status VARCHAR(10) NOT NULL CHECK (status IN ('Open','Fixed')),
    UNIQUE(asset_id,vulnerability_id)
);


CREATE TABLE analysts (
    analyst_id INT IDENTITY(1,1) PRIMARY KEY,
    name NVARCHAR(100) NOT NULL,
    email NVARCHAR(150) NOT NULL UNIQUE
);


CREATE TABLE incidents (
    incident_id INT IDENTITY(1,1) PRIMARY KEY,
    finding_id INT NOT NULL REFERENCES findings(finding_id),
    analyst_id INT NOT NULL REFERENCES analysts(analyst_id),
    title NVARCHAR(100) NOT NULL,
    priority INT NOT NULL CHECK (priority BETWEEN 1 AND 4),
    status VARCHAR(16) NOT NULL CHECK (status IN ('New','Investigating','Resolved','Closed')),
    created_at DATETIME2 NOT NULL,
    acknowledged_at DATETIME2 NULL,
    escalated BIT NOT NULL DEFAULT 0
);


CREATE TABLE incident_actions (
    action_id INT IDENTITY(1,1) PRIMARY KEY,
    incident_id INT NOT NULL REFERENCES incidents(incident_id),
    analyst_id INT NOT NULL REFERENCES analysts(analyst_id),
    operator_name NVARCHAR(100) NOT NULL,
    note NVARCHAR(500) NOT NULL,
    acted_at DATETIME2 NOT NULL
);


CREATE TABLE remediation_tasks (
    task_id INT IDENTITY(1,1) PRIMARY KEY,
    finding_id INT NOT NULL REFERENCES findings(finding_id),
    description NVARCHAR(200) NOT NULL,
    status VARCHAR(12) NOT NULL CHECK (status IN ('Open','Completed'))
);


-- Infrastructure only. Rows are removed after MongoDB acknowledges delivery.
CREATE TABLE pending_logs (
    event_id VARCHAR(36) PRIMARY KEY,
    payload NVARCHAR(MAX) NOT NULL
);

COMMIT;
GO

CREATE VIEW finding_risk AS
SELECT f.finding_id, a.asset_id, a.name AS asset, v.name AS vulnerability,
       v.severity, a.criticality, v.severity * a.criticality AS risk_score, f.status
FROM findings f JOIN assets a ON f.asset_id=a.asset_id
JOIN vulnerabilities v ON f.vulnerability_id=v.vulnerability_id;
GO
