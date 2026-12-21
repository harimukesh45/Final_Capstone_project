import io
import sqlite3
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta
from unittest.mock import patch

import mongomock
from pymongo.errors import AutoReconnect
from dao.activity_log_dao import ActivityLogDAO
from dao.security_service_impl import SecurityServiceImpl
from exception.custom_exceptions import (
    AnalystFull,
    DuplicateFinding,
    EscalationRequired,
    InvalidInput,
    InvalidTransition,
    PendingTasks,
    RecordNotFound,
)
from main.main_module import MainModule
from tests.support import sample_database


class FunctionalityTests(unittest.TestCase):
    def setUp(self):
        self.db = sample_database()
        self.addCleanup(self.db.close)
        self.now = datetime(2026, 12, 20, 9)
        self.audit = ActivityLogDAO(mongomock.MongoClient().test_logs)
        self.s = SecurityServiceImpl("Hari", self.audit, self.db, lambda: self.now)
        self.s.escalate_due()  # process seeded incident 2

    def test_asset_crud(self):
        key = self.s.save_asset("Test", 2)
        self.s.save_asset("Changed", 3, key)
        self.assertEqual(self.s.assets()[-1]["name"], "Changed")
        self.s.delete_asset(key)
        self.assertEqual(len(self.s.assets()), 5)

    def test_protected_asset(self):
        with self.assertRaises(InvalidInput):
            self.s.delete_asset(1)

    def test_br1_reuse_across_assets(self):
        result = self.s.record_vulnerability(1, "Logging gap", 2)
        self.assertEqual(result["risk_score"], 8)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM vulnerabilities").fetchone()[0], 5)

    def test_br1_reject_duplicate(self):
        with self.assertRaises(DuplicateFinding):
            self.s.record_vulnerability(1, "missing PATCH", 4)

    def test_risk_updates_with_criticality(self):
        self.assertEqual(self.s.findings()[0]["risk_score"], 12)
        self.s.save_asset("Web Server", 2, 1)
        self.assertEqual(self.s.findings()[0]["risk_score"], 6)

    def test_new_vulnerability(self):
        result = self.s.record_vulnerability(5, "New issue", 1)
        self.assertEqual((result["risk_score"], result["level"]), (1, "Low"))

    def test_br2_block_close(self):
        with self.assertRaises(PendingTasks):
            self.s.update_incident(1, "Closing", "Closed")
        self.assertEqual(self.s.incidents()[0]["status"], "Resolved")

    def test_br2_allow_close(self):
        self.s.complete_task(1)
        self.s.update_incident(1, "Verified", "Closed")
        self.assertEqual(self.s.incidents()[0]["status"], "Closed")

    def test_last_task_fixes_finding(self):
        key = self.s.create_task(1, "Verify installation")
        self.assertFalse(self.s.complete_task(1))
        self.assertEqual(self.s.findings()[0]["status"], "Open")
        self.assertTrue(self.s.complete_task(key))
        self.assertEqual(self.s.findings()[0]["status"], "Fixed")

    def test_br3_fifth_allowed(self):
        for n in range(4):
            self.s.raise_incident(7, f"Review {n}", 1, 2)
        self.assertEqual(self.s.analysts()[1]["availability"], "Full")

    def test_br3_sixth_denied(self):
        with self.assertRaises(AnalystFull):
            self.s.raise_incident(7, "Review", 1, 1)

    def test_reassignment_checks_limit(self):
        with self.assertRaises(AnalystFull):
            self.s.update_incident(6, "Transfer", analyst_id=1)
        self.s.update_incident(6, "Transfer", analyst_id=3)
        self.assertEqual(self.s.history(6)[-1]["analyst_id"], 3)

    def test_br4_acknowledged_in_time(self):
        key = self.s.raise_incident(7, "Urgent", 4, 3)
        self.now += timedelta(minutes=14)
        self.s.update_incident(key, "Acknowledged", "Investigating")
        self.now += timedelta(hours=1)
        self.assertEqual(self.s.escalate_due(), [])

    def test_br4_deadline_during_input(self):
        key = self.s.raise_incident(7, "Urgent", 4, 3)
        self.now += timedelta(minutes=15)
        with self.assertRaises(EscalationRequired):
            self.s.update_incident(key, "Late", "Investigating")
        self.assertEqual(self.s.incidents()[-1]["alert"], "Escalated")
        self.assertEqual(self.s.escalate_due(), [])

    def test_br4_refresh_boundary(self):
        key = self.s.raise_incident(7, "Urgent", 4, 3)
        self.now += timedelta(seconds=899)
        self.assertEqual(self.s.escalate_due(), [])
        self.now += timedelta(seconds=1)
        self.assertEqual(self.s.escalate_due(), [key])

    def test_lifecycle_and_action_only(self):
        key = self.s.raise_incident(7, "Review", 1, 3)
        self.s.update_incident(key, "Collected evidence")
        for state in ("Investigating", "Resolved", "Closed"):
            self.s.update_incident(key, "Progress", state)
            self.assertEqual(self.s.incidents()[-1]["status"], state)
        self.assertEqual(len(self.s.history(key)), 5)

    def test_skip_stage_denied(self):
        with self.assertRaises(InvalidTransition):
            self.s.update_incident(6, "Skip", "Closed")

    def test_r1_severity(self):
        self.assertEqual(
            [(r["severity"], r["open_findings"]) for r in self.s.report(1)],
            [(4, 3), (3, 6), (2, 2), (1, 3)],
        )

    def test_r2_totals(self):
        self.assertEqual([r["total_risk"] for r in self.s.report(2)], [40, 36, 18, 16, 4])

    def test_r2_limit(self):
        for n in range(9):
            key = self.s.save_asset(f"Lab {n}", 1)
            self.s.record_vulnerability(key, "Logging gap", 2)
        self.assertEqual(len(self.s.report(2)), 10)

    def test_r3_idle_analysts(self):
        self.assertEqual([r["open_incidents"] for r in self.s.report(3)], [5, 1, 0, 0, 0])

    def test_missing_id(self):
        with self.assertRaises(RecordNotFound):
            self.s.complete_task(999)

    def test_invalid_inputs(self):
        for name, value in [("", 1), ("A", 0), ("B", 5), ("C", "abc")]:
            with self.subTest(name=name), self.assertRaises(InvalidInput):
                self.s.save_asset(name, value)
        with self.assertRaises(InvalidInput):
            self.audit.search(dates=("2026-02-30", "2026-03-01"))

    def test_rollback_on_failed_second_write(self):
        self.db.execute("""CREATE TRIGGER reject_finding BEFORE INSERT ON findings
                          BEGIN SELECT RAISE(ABORT,'forced failure'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.s.record_vulnerability(1, "Rollback example", 3)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM vulnerabilities").fetchone()[0], 5)

    def test_mongo_filter_and_counts(self):
        key = self.s.add_analyst("Devi", "devi@example.org")
        self.now += timedelta(days=1)
        self.s.add_analyst("Ram", "ram@example.org")
        self.s.flush_logs()
        self.assertEqual(self.audit.search(key)[0]["performed_by"], "Hari")
        self.assertEqual(len(self.audit.search(dates=("2026-12-21", "2026-12-21"))), 1)
        self.assertIn({"operation": "add_analyst", "count": 2}, self.audit.counts())

    def test_delivery_retry_does_not_duplicate(self):
        self.s.save_asset("Retry", 1)
        real = self.audit.logs.update_one

        def interrupted(*args, **kwargs):
            real(*args, **kwargs)
            raise AutoReconnect("interrupt after write")

        with patch.object(self.audit.logs, "update_one", side_effect=interrupted):
            with self.assertRaises(AutoReconnect):
                self.s.flush_logs()
        self.s.flush_logs()
        self.assertEqual(len(self.audit.search()), 2)

    def test_console_navigation(self):
        output = io.StringIO()
        answers = [
            "bad",
            "1",
            "2",
            "0",
            "2",
            "5",
            "Demo issue",
            "2",
            "3",
            "4",
            "2",
            "0",
            "5",
            "2",
            "0",
            "6",
            "2",
            "0",
            "7",
            "1",
            "2",
            "3",
            "0",
            "8",
            "4",
            "0",
            "0",
        ]
        with patch("builtins.input", side_effect=answers), redirect_stdout(output):
            MainModule(self.s).run()
        for phrase in [
            "whole number",
            "Finding created",
            "Demo issue",
            "Escalated",
            "Full",
            "total_risk",
            "record_vulnerability",
        ]:
            self.assertIn(phrase, output.getvalue())

    def test_console_full_workflow(self):
        answers = [
            "2",
            "5",
            "Missing patch",
            "4",
            "4",
            "1",
            "16",
            "Lab patch",
            "3",
            "3",
            "3",
            "7",
            "y",
            "n",
            "Started",
            "0",
            "6",
            "1",
            "16",
            "Install update",
            "3",
            "6",
            "0",
            "4",
            "3",
            "7",
            "y",
            "n",
            "Verified",
            "3",
            "7",
            "y",
            "n",
            "Finished",
            "4",
            "7",
            "0",
            "8",
            "1",
            "2",
            "7",
            "3",
            "2026-12-20",
            "2026-12-20",
            "0",
            "0",
        ]
        with patch("builtins.input", side_effect=answers), redirect_stdout(io.StringIO()):
            MainModule(self.s).run()
        self.assertEqual(self.s.incidents()[-1]["status"], "Closed")
        self.assertEqual(self.s.findings()[-1]["status"], "Fixed")
        self.assertEqual(len(self.s.history(7)), 4)
        self.assertTrue(any(row["operation"] == "update_incident" for row in self.audit.search(7)))
