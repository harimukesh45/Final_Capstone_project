USE SecurityOperations;
GO

-- R1
SELECT severity, COUNT(*) AS open_findings FROM finding_risk
WHERE status='Open' GROUP BY severity ORDER BY severity DESC;
GO

-- R2
SELECT TOP (10) asset_id, asset, SUM(risk_score) AS total_risk
FROM finding_risk WHERE status='Open'
GROUP BY asset_id, asset ORDER BY total_risk DESC, asset_id;
GO

-- R3
SELECT a.analyst_id, a.name, COUNT(i.incident_id) AS open_incidents
FROM analysts a LEFT JOIN incidents i
ON a.analyst_id=i.analyst_id AND i.status <> 'Closed'
GROUP BY a.analyst_id,a.name ORDER BY a.analyst_id;
GO
