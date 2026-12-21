import unittest
from entity.asset import Asset
from entity.vulnerability import Vulnerability
from entity.finding import Finding
from entity.analyst import Analyst
from entity.incident import Incident
from entity.incident_action import IncidentAction
from entity.remediation_task import RemediationTask


class EntityTests(unittest.TestCase):
    def check_properties(self, model, fields):
        empty = model()
        populated = model(*range(1, len(fields) + 1))
        for number, field in enumerate(fields, 1):
            with self.subTest(field=field):
                self.assertIsInstance(getattr(model, field), property)
                self.assertIsNone(getattr(empty, field))
                self.assertEqual(getattr(populated, field), number)
                setattr(empty, field, number + 10)
                self.assertEqual(getattr(empty, field), number + 10)
                self.assertEqual(getattr(populated, field), number)

    def test_asset(self):
        self.check_properties(Asset, ["asset_id", "name", "criticality"])

    def test_vulnerability(self):
        self.check_properties(Vulnerability, ["vulnerability_id", "name", "severity"])

    def test_finding(self):
        self.check_properties(Finding, ["finding_id", "asset_id", "vulnerability_id", "status"])

    def test_analyst(self):
        self.check_properties(Analyst, ["analyst_id", "name", "email"])

    def test_incident(self):
        self.check_properties(
            Incident,
            [
                "incident_id",
                "finding_id",
                "analyst_id",
                "title",
                "priority",
                "status",
                "created_at",
                "acknowledged_at",
                "escalated",
            ],
        )

    def test_incident_action(self):
        self.check_properties(
            IncidentAction,
            ["action_id", "incident_id", "analyst_id", "operator_name", "note", "acted_at"],
        )

    def test_remediation_task(self):
        self.check_properties(RemediationTask, ["task_id", "finding_id", "description", "status"])
