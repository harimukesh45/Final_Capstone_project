# Security Operations Incident and Vulnerability Manager

Hexaware Python capstone • Python 3.13 • SQL Server with Windows Authentication • Local MongoDB

A menu-driven console application for SOC analysts and managers. Record a vulnerability against an asset in one step, assign an incident, track actions, complete remediation and review risk. The console asks for an operator name for auditing. This is a classroom project without login or role enforcement.

## Start on Windows

Install Python 3.13, Microsoft SQL Server Database Engine (Express or Developer), Microsoft ODBC Driver 18 for SQL Server and MongoDB Community Server. Start both database services. SSMS and MongoDB Compass are optional clients. Extract the ZIP and open a terminal inside the folder containing this README.

1. Check the server name in **config/config.ini** against your working SSMS Windows Authentication connection. The default is **localhost\SQLEXPRESS**. Use the exact instance name shown in SSMS if it differs. Leave the port blank for a named instance. MongoDB defaults to **mongodb://127.0.0.1:27017/**. A private config/local.ini can override individual settings. Keep passwords out of Git. Local certificate trust is enabled for the classroom instance.
2. Install dependencies and run the offline tests. No PowerShell activation is needed.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run_tests.py
```

3. Create and seed the **SecurityOperations** database once using a Windows account with database creation permission. The setup command skips an existing database. Alternatively execute **sql/schema.sql** and then **sql/sample_data.sql** in SSMS on a fresh installation. Choose one setup method. The app loads the queries in **sql/reports.sql** directly.

```powershell
.\.venv\Scripts\python.exe -m util.setup_database
.\.venv\Scripts\python.exe -m util.check_setup
.\.venv\Scripts\python.exe -m main.main_module
```

4. Enter your operator name. For subsequent runs double-click **start.bat**. Use 0 to go back or exit. MongoDB creates **security_operations_logs.activity_log** on the first successful log delivery.

If SQL setup fails, verify the ODBC driver name, instance, service and Windows permissions. For a partially created database inspect it in SSMS before completing missing steps. No script drops data. If MongoDB is offline, start its service and return to a menu for automatic retry. The check command runs both connection checks and all three report queries without editing business records.

## How to follow the Python code

Start with option 2, Record vulnerability. It shows the path from keyboard input to both databases.

1. In **main/main_module.py**, start at main(). It creates the service and runs the console. The menu loop reads one number. The main_choice method uses if and elif to choose an action.
2. For option 2, record() reads the asset ID, vulnerability name and severity. Each input has its own variable.
3. In **dao/security_service_impl.py**, record_vulnerability() looks up the asset, reuses or creates the vulnerability and saves their link. For a Lab VM with criticality 1 and a missing patch with severity 4, the risk score is 4.
4. The same method calls _log() to save the event in pending_logs. The transaction helper in **util/db_connection.py** commits the finding and event together. If a step fails it undoes the changes. The word yield lets the service use the cursor inside the with block.
5. The console displays the result. At the next refresh, flush_logs() calls deliver() in **dao/activity_log_dao.py**. MongoDB stores the event and SQL removes the pending row.

For the four rules, look at record_vulnerability() for duplicates, _open_task_count() for closure, _check_capacity() for workload and escalate_due() for overdue critical incidents. NEXT_STAGE maps each incident stage to its permitted next stage.

## Tests

Run from the project root using the virtual environment created above.

| File | Coverage | Command after activating the environment |
|---|---|---|
| tests/test_entities.py | 7 tests, one per model, including all properties, default values, positional construction and instance independence | python -m unittest tests.test_entities -v |
| tests/test_functionality.py | 28 tests for business workflows, reports, validation, rollback, audit, retries and console input | python -m unittest tests.test_functionality -v |
| run_tests.py | Runs both suites and returns an error code on failure | python run_tests.py |

[Recorded test output](docs/test_results.txt) was generated with Python 3.13. Tests build fresh in-memory SQLite tables from the supplied schema and sample rows. **tests/support.py** translates SQL Server syntax for test execution. MongoDB uses mongomock. They do not access your live data. The tests do not verify Windows authentication, T-SQL dialect compatibility on a running server or the actual MongoDB service. Run the connection check and the demo below on your Windows installation before submission.

## Eight main options

| Option | What to do |
|---|---|
| 1 · Manage assets | Add, list, edit or delete an unreferenced asset. Changes to criticality immediately affect risk. |
| 2 · Record vulnerability | Select an asset, enter a vulnerability name and severity. Existing names reuse their severity. A mismatch prompts correction. The service creates the finding. |
| 3 · View findings | See asset, vulnerability, severity, criticality, calculated risk, level and status. |
| 4 · Manage incidents | Raise and assign together. View incidents, advance one stage, reassign, record a note or inspect history. Answer N to both update prompts for a note alone. |
| 5 · Manage analysts | Register an analyst or view workload and availability. |
| 6 · Manage remediation tasks | Create, list or complete tasks. The last completed task fixes the finding. |
| 7 · View reports | R1 open findings by severity, R2 ten highest total open risks, R3 open incidents per analyst including idle staff. |
| 8 · Activity logs | Browse, filter by record ID across operations, filter by inclusive UTC dates or aggregate counts by operation. |

## Ten-minute demonstration

Use a fresh sample database. IDs below assume the original seed and no prior edits.

1. **Minutes 0–2.** Enter your name. Incident 2 starts overdue and escalates on refresh. Open 4 → 2 to see its alert and 4 → 4 to read its history. View 5 → 2. Arun holds five incidents.
2. **Minutes 2–4.** Open 7. R1 should show 3 critical, 6 high, 2 medium and 3 low. R2 starts at 40, 36, 18, 16 and 4. R3 shows 5, 1, 0, 0, 0. In 4 → 1 choose finding 7, enter a title and priority 3, then analyst 1. The sixth assignment is blocked. Do this before closing incident 1.
3. **Minutes 4–6.** In 4 → 3 choose incident 1, advance to Closed, decline reassignment and enter a note. Task 1 blocks closure. Complete task 1 via 6 → 3. Repeat the incident update to close it successfully.
4. **Minutes 6–8.** Choose 2, asset 5, Missing patch, severity 4. Risk is 4 × 1 = 4. Repeat to demonstrate duplicate rejection. View the result in 3. Raise a new incident for this finding and assign analyst 3. Advance to Investigating to acknowledge it.
5. **Minutes 8–10.** Show the action history and activity counts. Search by incident ID, show the UTC date filter, and run both test suites. Explain transaction rollback and the difference between incident status and finding status.

## Design and assumptions

![Seven business entities](docs/ER_Diagram.png)

PK means primary key, FK means foreign key and U means unique. Each crow's foot is the zero-to-many side. The combination of asset ID and vulnerability ID is unique in findings. The diagram shows the seven business tables. The independent pending_logs delivery queue has no business relationships.

- **entity/** contains seven encapsulated data classes. **dao/** contains the abstract contract, service implementation and MongoDB class. **util/** contains configuration, database helpers, validators and setup checks. **exception/** defines domain errors. **main/** handles keyboard input, errors and menus.
- **BR1** uses a duplicate check and a composite unique constraint, including fixed findings. Vulnerability names are matched case-insensitively. Scores are calculated in the finding_risk view to avoid stale values. Severity, criticality and priority use 1 Low, 2 Medium, 3 High and 4 Critical. Score = severity × criticality. Levels are 1–3 Low, 4–6 Medium, 7–11 High and 12–16 Critical. R2 sums open scores per asset and excludes assets with no open findings.
- **BR2** ties each incident to one finding. Multiple incidents can share a finding and its tasks. Any open task blocks closure. With no tasks, closure is allowed. A finding is fixed only by completing its last task. Fixed findings cannot receive new tasks or incidents.
- **BR3** counts all stages except Closed toward an analyst's limit of five. Creation and reassignment use the same capacity check. Incident actions store the assigned analyst and the operator who made the change.
- **BR4** uses UTC. New → Investigating acknowledges the incident, followed by Resolved → Closed. At or after 15 minutes an unacknowledged priority-4 incident receives a persistent Escalated flag on the next menu refresh or update check. There is no background timer during idle input. If a deadline passes during input, escalation is committed and the operator can retry the update.
- The SQL service uses parameterised statements, serializable transactions and rollback on errors. Recording a vulnerability and completing the last task are examples of multi-table writes. The SQL connection is shared for the console session and closed on exit. Cursors close after each transaction.
- SQL business actions and report/list reads queue one audit event in the same transaction. Collection-level views use a null record ID. Delivery uses an event UUID for safe retries in MongoDB. Audit browsing and delivery do not log themselves. Audit documents include the operation, record ID, operator, UTC timestamp and nested details.
- **AI disclosure.** OpenAI ChatGPT assisted with design, implementation, tests and documentation. Review the code and reproduce the demo before presenting it.

## Console examples

These images render captured console output from the automated test environment. They show the new finding and the changed risk ranking after adding it. For live evidence, capture the same screens on your Windows installation.

![Record a vulnerability](docs/console_1.png)

![Risk report](docs/console_2.png)

## Sprint review guide

| Days | Review |
|---|---|
| 1–3 | Explain the ER diagram, junction table, sample data, three queries and entity tests. |
| 4–7 | Demonstrate connections, the service contract, exception handling, transactions and audit delivery. |
| 8–10 | Show all eight menu options, both demo scenarios and the combined test result. |

For Git-based delivery tag actual review commits sprint-1, sprint-2 and sprint-3 as they occur. This package is a ZIP submission and contains no fabricated sprint history.
"# Final_Capstone_project" 
