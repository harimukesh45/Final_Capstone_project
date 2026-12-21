# Security Operations Incident and Vulnerability Manager

## Project Description

This Python console application helps Security Operations Centre (SOC) analysts and managers decide which vulnerabilities to address first. It scores each finding by multiplying vulnerability severity by asset criticality. Teams can then assign incidents to analysts, track response actions and verify that remediation tasks are complete before closing an incident.

The application stores operational records in SQL Server and maintains an activity log in MongoDB. ChatGPT assisted with project design, implementation, testing and documentation.

## Sprint 1 — Database and Domain Model (Days 1–3)

| Task | Work completed |
| --- | --- |
| Project structure | Organised the Python code into packages for entities, data access, exceptions, utilities, the console menu and tests. |
| ER diagram | Mapped seven core entities and showed how findings link assets to vulnerabilities. |
| Database schema | Created SQL Server tables with primary keys, foreign keys and constraints. Added sample data for demonstrations. |
| SQL reports | Wrote queries to count open findings by severity, rank the ten assets with the highest total open risk and show each analyst’s open incident count. |
| Entity classes | Created Python classes for assets, vulnerabilities, findings, analysts, incidents, incident actions and remediation tasks. |

## Sprint 2 — Data Access and Business Logic (Days 4–7)

| Task | Work completed |
| --- | --- |
| Database connections | Added configuration readers and connection utilities for SQL Server and MongoDB. |
| Data access | Defined a service interface and implemented database operations using parameterised SQL queries and transactions. |
| Assets and findings | Added asset management, duplicate finding checks and risk scores that update when asset criticality changes. |
| Incident management | Implemented incident assignment, reassignment, action history and status changes from New to Investigating, Resolved and Closed. |
| Workload and escalation | Limited each analyst to five open incidents. Added a check that flags critical incidents left unacknowledged for 15 minutes when the menu refreshes or an update is attempted. |
| Remediation | Added task creation and completion. Blocked incident closure while related tasks remain open. |
| Error handling and logging | Created custom exceptions for missing records and rule violations. Queued activity records for delivery to MongoDB with retry support. |

## Sprint 3 — Console Application, Testing and Delivery (Days 8–10)

| Task | Work completed |
| --- | --- |
| Console menu | Connected the menu to asset, finding, incident, analyst and remediation workflows. Added options to view reports, browse activity logs and exit. |
| Input validation | Added prompts and error messages so users can correct invalid entries and continue using the menu. |
| Automated testing | Tested entity classes, risk calculations, incident rules, reports and activity logging. The included test report records 35 passing tests. |
| Documentation | Prepared the README, ER diagram and console screenshots showing how a new finding changes the risk ranking. |
| Delivery | Packaged the source code, database scripts, startup script, tests and documentation in a ZIP archive. |
