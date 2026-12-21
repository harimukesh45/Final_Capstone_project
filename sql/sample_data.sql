USE SecurityOperations;
GO
SET XACT_ABORT ON;
BEGIN TRANSACTION;

IF EXISTS (SELECT 1 FROM assets) OR IDENT_CURRENT('assets') > 1
    THROW 50001, 'Seed only a freshly created schema.', 1;

INSERT INTO assets(name,criticality) VALUES
('Web Server',4),('Database Server',4),('Finance PC',3),('HR Laptop',2),('Lab VM',1);

INSERT INTO vulnerabilities(name,severity) VALUES
('Outdated component',3),('Missing patch',4),('Excess permissions',3),
('Missing inventory label',1),('Logging gap',2);

INSERT INTO analysts(name,email) VALUES
('Arun','arun@example.org'),('Priya','priya@example.org'),('Karthik','karthik@example.org'),
('Meena','meena@example.org'),('Divya','divya@example.org');

INSERT INTO findings(asset_id,vulnerability_id,status) VALUES
(1,1,'Open'),(1,2,'Open'),(1,3,'Open'),(2,2,'Open'),(2,3,'Open'),
(2,5,'Open'),(3,1,'Open'),(3,4,'Open'),(3,5,'Open'),(4,1,'Open'),
(4,2,'Open'),(4,4,'Open'),(5,3,'Open'),(5,4,'Open'),(5,5,'Fixed');


INSERT INTO incidents(finding_id,analyst_id,title,priority,status,created_at,acknowledged_at)
VALUES
(1,1,'Web review',3,'Resolved','2026-01-10T09:00:00','2026-01-10T09:05:00'),
(2,1,'Urgent patch',4,'New','2026-01-10T09:10:00',NULL),
(3,1,'Access review',3,'New','2026-01-10T09:20:00',NULL),
(4,1,'Database maintenance',2,'New','2026-01-10T09:30:00',NULL),
(5,1,'Permission review',3,'New','2026-01-10T09:40:00',NULL),
(6,2,'Audit gap',2,'New','2026-01-10T09:50:00',NULL);


INSERT INTO incident_actions(incident_id,analyst_id,operator_name,note,acted_at)
SELECT incident_id,analyst_id,'Seed', 'Incident created',created_at FROM incidents;

INSERT INTO incident_actions(incident_id,analyst_id,operator_name,note,acted_at)
VALUES (1,1,'Seed','Investigating','2026-01-10T09:05:00'),(1,1,'Seed','Resolved pending patch','2026-01-10T09:09:00');
INSERT INTO remediation_tasks(finding_id,description,status) VALUES
(1,'Update web component','Open'),(2,'Apply patch','Open'),(3,'Review accounts','Open'),
(4,'Schedule downtime','Open'),(15,'Enable logs','Completed');

COMMIT;

GO
