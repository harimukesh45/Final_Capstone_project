import json
import re
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from dao.security_service import SecurityService
from entity.asset import Asset
from entity.analyst import Analyst
from entity.vulnerability import Vulnerability
from entity.finding import Finding
from entity.incident import Incident
from entity.incident_action import IncidentAction
from entity.remediation_task import RemediationTask
from exception.custom_exceptions import (
    InvalidInput,
    DuplicateFinding,
    PendingTasks,
    AnalystFull,
    RecordNotFound,
    EscalationRequired,
    InvalidTransition,
)
from util.db_connection import DBConnection, transaction
from util.property_util import ROOT
from util.input_validator import clean, number

# The first SQL batch selects the database. The next three are the reports.
report_file = ROOT / "sql/reports.sql"
batches = report_file.read_text().split("\nGO\n")
REPORTS = [batches[1], batches[2], batches[3]]

NEXT_STAGE = {"New": "Investigating", "Investigating": "Resolved", "Resolved": "Closed"}


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def risk_level(score):
    if score >= 12:
        return "Critical"
    if score >= 7:
        return "High"
    if score >= 4:
        return "Medium"
    return "Low"


class SecurityServiceImpl(SecurityService):
    connection = None

    def __init__(self, operator, audit, connection=None, clock=utc_now):
        self.operator = clean(operator)
        self.audit = audit
        self.clock = clock
        if connection is None:
            SecurityServiceImpl.connection = DBConnection.get_connection()
        else:
            self.connection = connection  # isolated test database

    # Keep action copy of each event in SQL until MongoDB confirms delivery.

    def _log(self, cursor, operation, record_id, **details):
        event = {
            "operation": operation,
            "record_id": record_id,
            "performed_by": self.operator,
            "timestamp": self.clock().isoformat(),
            "details": details,
        }
        cursor.execute(
            "INSERT INTO pending_logs(event_id,payload) VALUES (?,?)",
            (str(uuid4()), json.dumps(event)),
        )

    def flush_logs(self):
        with transaction(self.connection) as cursor:
            self.audit.deliver(cursor)

    @staticmethod
    def _get_record(cursor, sql, key):
        cursor.execute(sql, (number(key),))
        row = cursor.fetchone()
        if row is None:
            raise RecordNotFound(f"Record {key} does not exist.")
        return row

    @staticmethod
    def _insert(cursor, sql, values):
        cursor.execute(sql, values)
        return cursor.fetchone()[0]

    def _fetch_rows(self, operation, sql, args=(), key=None):
        with transaction(self.connection) as cursor:
            if args:
                cursor.execute(sql, args)
            else:
                cursor.execute(sql)
            # A column name becomes action key in each row, for example row["status"].
            rows = []
            for row in cursor.fetchall():
                record = {}
                for index, column in enumerate(cursor.description):
                    column_name = column[0]
                    record[column_name] = row[index]
                rows.append(record)

            self._log(cursor, operation, key, rows=len(rows))
            return rows

    # Assets and findings
    def assets(self):
        return self._fetch_rows("view_assets", "SELECT * FROM assets ORDER BY asset_id")

    def save_asset(self, name, criticality, asset_id=None):
        if asset_id is not None:
            asset_id = number(asset_id)
        asset = Asset(asset_id, clean(name), number(criticality, 4))

        with transaction(self.connection) as cursor:
            if asset.asset_id is None:
                asset.asset_id = self._insert(
                    cursor,
                    "INSERT INTO assets(name,criticality) OUTPUT INSERTED.asset_id VALUES (?,?)",
                    (asset.name, asset.criticality),
                )
                operation = "add_asset"
            else:
                self._get_record(
                    cursor, "SELECT asset_id FROM assets WHERE asset_id=?", asset.asset_id
                )
                cursor.execute(
                    "UPDATE assets SET name=?,criticality=? WHERE asset_id=?",
                    (asset.name, asset.criticality, asset.asset_id),
                )
                operation = "update_asset"
            self._log(
                cursor, operation, asset.asset_id, name=asset.name, criticality=asset.criticality
            )
            return asset.asset_id

    def delete_asset(self, asset_id):
        key = number(asset_id)
        with transaction(self.connection) as cursor:
            self._get_record(cursor, "SELECT asset_id FROM assets WHERE asset_id=?", key)
            cursor.execute("SELECT COUNT(*) FROM findings WHERE asset_id=?", (key,))
            finding_count = cursor.fetchone()[0]
            if finding_count > 0:
                raise InvalidInput("This asset has findings and cannot be deleted.")
            cursor.execute("DELETE FROM assets WHERE asset_id=?", (key,))
            self._log(cursor, "delete_asset", key)

    def record_vulnerability(self, asset_id, name, severity):
        asset_id = number(asset_id)
        vulnerability = Vulnerability(None, clean(name), number(severity, 4))
        with transaction(self.connection) as cursor:
            asset = self._get_record(
                cursor, "SELECT criticality FROM assets WHERE asset_id=?", asset_id
            )
            criticality = asset[0]

            # Reuse an existing definition, but only once per asset.
            cursor.execute(
                "SELECT vulnerability_id, severity FROM vulnerabilities WHERE LOWER(name)=LOWER(?)",
                (vulnerability.name,),
            )
            existing = cursor.fetchone()
            if existing is None:
                sql = """INSERT INTO vulnerabilities(name,severity)
                         OUTPUT INSERTED.vulnerability_id VALUES (?,?)"""
                vulnerability.vulnerability_id = self._insert(
                    cursor, sql, (vulnerability.name, vulnerability.severity)
                )
            else:
                vulnerability.vulnerability_id, saved_severity = existing
                sql = "SELECT finding_id FROM findings WHERE asset_id=? AND vulnerability_id=?"
                cursor.execute(sql, (asset_id, vulnerability.vulnerability_id))
                if cursor.fetchone() is not None:
                    raise DuplicateFinding("This vulnerability is already linked to this asset.")
                if saved_severity != vulnerability.severity:
                    raise InvalidInput(
                        f"Existing vulnerability has severity {saved_severity}. Use that value."
                    )

            # Link the definition to this asset in the same transaction.
            finding = Finding(None, asset_id, vulnerability.vulnerability_id, "Open")
            finding.finding_id = self._insert(
                cursor,
                "INSERT INTO findings(asset_id,vulnerability_id,status) OUTPUT INSERTED.finding_id VALUES (?,?,?)",
                (finding.asset_id, finding.vulnerability_id, finding.status),
            )
            score = criticality * vulnerability.severity
            self._log(
                cursor,
                "record_vulnerability",
                finding.finding_id,
                asset=asset_id,
                vulnerability=vulnerability.vulnerability_id,
                risk=score,
            )
            return {
                "finding_id": finding.finding_id,
                "criticality": criticality,
                "severity": vulnerability.severity,
                "risk_score": score,
                "level": risk_level(score),
            }

    def findings(self):
        rows = self._fetch_rows("view_findings", "SELECT * FROM finding_risk ORDER BY finding_id")
        for row in rows:
            row["level"] = risk_level(row["risk_score"])
        return rows

    # Analysts and incident assignments
    def add_analyst(self, name, email):
        analyst = Analyst(None, clean(name), clean(email, 150))
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", analyst.email):
            raise InvalidInput("Enter a valid email address.")
        with transaction(self.connection) as cursor:
            key = self._insert(
                cursor,
                "INSERT INTO analysts(name,email) OUTPUT INSERTED.analyst_id VALUES (?,?)",
                (analyst.name, analyst.email),
            )
            self._log(cursor, "add_analyst", key, name=analyst.name)
            return key

    def analysts(self):
        rows = self._fetch_rows("view_analysts", REPORTS[2])
        for row in rows:
            if row["open_incidents"] >= 5:
                row["availability"] = "Full"
            else:
                row["availability"] = "Available"
        return rows

    def _check_capacity(self, cursor, analyst_id):
        self._get_record(cursor, "SELECT analyst_id FROM analysts WHERE analyst_id=?", analyst_id)
        sql = "SELECT COUNT(*) FROM incidents WHERE status<>'Closed' AND analyst_id=?"
        cursor.execute(sql, (analyst_id,))
        open_count = cursor.fetchone()[0]
        if open_count >= 5:
            raise AnalystFull("Analyst already has five open incidents. Choose another.")

    def _check_open_finding(self, cursor, finding_id):
        finding = self._get_record(
            cursor, "SELECT status FROM findings WHERE finding_id=?", finding_id
        )
        if finding[0] != "Open":
            raise InvalidInput("Select an open finding.")

    def _open_task_count(self, cursor, finding_id):
        sql = "SELECT COUNT(*) FROM remediation_tasks WHERE status='Open' AND finding_id=?"
        cursor.execute(sql, (finding_id,))
        return cursor.fetchone()[0]

    def _save_action(self, cursor, key, analyst, note):
        action = IncidentAction(None, key, analyst, self.operator, note, self.clock())
        cursor.execute(
            "INSERT INTO incident_actions(incident_id,analyst_id,operator_name,note,acted_at) VALUES (?,?,?,?,?)",
            (
                action.incident_id,
                action.analyst_id,
                action.operator_name,
                action.note,
                action.acted_at,
            ),
        )

    def raise_incident(self, finding_id, title, priority, analyst_id):
        incident = Incident(
            finding_id=number(finding_id),
            analyst_id=number(analyst_id),
            title=clean(title),
            priority=number(priority, 4),
            status="New",
            created_at=self.clock(),
            escalated=False,
        )
        with transaction(self.connection) as cursor:
            self._check_open_finding(cursor, incident.finding_id)

            self._check_capacity(cursor, incident.analyst_id)
            incident.incident_id = self._insert(
                cursor,
                """INSERT INTO incidents(finding_id,analyst_id,title,priority,status,created_at)
                OUTPUT INSERTED.incident_id VALUES (?,?,?,?,?,?)""",
                (
                    incident.finding_id,
                    incident.analyst_id,
                    incident.title,
                    incident.priority,
                    incident.status,
                    incident.created_at,
                ),
            )
            self._save_action(
                cursor, incident.incident_id, incident.analyst_id, "Created and assigned"
            )
            self._log(
                cursor,
                "raise_incident",
                incident.incident_id,
                finding=incident.finding_id,
                analyst=incident.analyst_id,
            )
            return incident.incident_id

    def incidents(self):
        return self._fetch_rows(
            "view_incidents",
            """SELECT incident_id,finding_id,title,priority,analyst_id,status,
            CASE WHEN escalated=1 THEN 'Escalated' ELSE '-' END AS alert,created_at
            FROM incidents ORDER BY incident_id""",
        )

    def history(self, incident_id):
        key = number(incident_id)
        with transaction(self.connection) as cursor:
            self._get_record(cursor, "SELECT incident_id FROM incidents WHERE incident_id=?", key)
        return self._fetch_rows(
            "incident_history",
            """SELECT acted_at,operator_name,analyst_id,note
            FROM incident_actions WHERE incident_id=? ORDER BY action_id""",
            (key,),
            key,
        )

    def escalate_due(self):
        cutoff = self.clock() - timedelta(minutes=15)
        with transaction(self.connection) as cursor:
            cursor.execute(
                """SELECT incident_id,analyst_id FROM incidents WHERE priority=4
                AND acknowledged_at IS NULL AND escalated=0 AND created_at<=?""",
                (cutoff,),
            )
            keys = []
            for key, analyst in cursor.fetchall():
                cursor.execute("UPDATE incidents SET escalated=1 WHERE incident_id=?", (key,))
                self._save_action(cursor, key, analyst, "Escalated automatically after 15 minutes")
                self._log(cursor, "escalate", key, reason="Acknowledgement overdue")
                keys.append(key)
            return keys

    def update_incident(self, incident_id, note, status=None, analyst_id=None):
        key, note = number(incident_id), clean(note, 350)
        # Commit escalation independently, even if the subsequent update is rejected.
        if key in self.escalate_due():
            raise EscalationRequired(
                "Deadline passed. Escalation saved. Review and retry the update."
            )
        with transaction(self.connection) as cursor:
            finding, old, owner = self._get_record(
                cursor,
                "SELECT finding_id,status,analyst_id FROM incidents WHERE incident_id=?",
                key,
            )
            if old == "Closed":
                raise InvalidTransition("Closed incidents are read-only.")
            # A note alone keeps the current stage. Otherwise advance one step.
            target = status or old
            if target != old and target != NEXT_STAGE[old]:
                raise InvalidTransition("Advance one stage at a time.")

            new_owner = owner
            if analyst_id is not None:
                new_owner = number(analyst_id)
                if new_owner != owner:
                    self._check_capacity(cursor, new_owner)

            if target == "Closed":
                if self._open_task_count(cursor, finding) > 0:
                    raise PendingTasks(
                        "Complete all pending tasks for this finding before closing."
                    )

            if old == "New" and target == "Investigating":
                cursor.execute(
                    "UPDATE incidents SET acknowledged_at=? WHERE incident_id=?",
                    (self.clock(), key),
                )
            cursor.execute(
                "UPDATE incidents SET status=?, analyst_id=? WHERE incident_id=?",
                (target, new_owner, key),
            )
            self._save_action(
                cursor, key, new_owner, f"{old} -> {target}, analyst {owner} -> {new_owner}: {note}"
            )
            self._log(cursor, "update_incident", key, status=target, analyst=new_owner, action=note)

    # Remediation
    def create_task(self, finding_id, description):
        task = RemediationTask(None, number(finding_id), clean(description, 200), "Open")
        with transaction(self.connection) as cursor:
            self._check_open_finding(cursor, task.finding_id)

            key = self._insert(
                cursor,
                "INSERT INTO remediation_tasks(finding_id,description,status) OUTPUT INSERTED.task_id VALUES (?,?,?)",
                (task.finding_id, task.description, task.status),
            )
            self._log(cursor, "create_task", key, finding=task.finding_id)
            return key

    def tasks(self):
        return self._fetch_rows("view_tasks", "SELECT * FROM remediation_tasks ORDER BY task_id")

    def complete_task(self, task_id):
        key = number(task_id)
        with transaction(self.connection) as cursor:
            finding, state = self._get_record(
                cursor, "SELECT finding_id,status FROM remediation_tasks WHERE task_id=?", key
            )
            if state == "Completed":
                raise InvalidInput("Task already completed.")
            cursor.execute(
                "UPDATE remediation_tasks SET status='Completed' WHERE task_id=?", (key,)
            )
            # Completing one task is enough only when no other task is open.
            fixed = self._open_task_count(cursor, finding) == 0

            if fixed:
                cursor.execute("UPDATE findings SET status='Fixed' WHERE finding_id=?", (finding,))
            self._log(cursor, "complete_task", key, finding=finding, fixed=fixed)
            return fixed

    def report(self, report_id):
        index = number(report_id, 3)
        return self._fetch_rows(f"report_{index}", REPORTS[index - 1], key=index)
