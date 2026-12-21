import pyodbc
from pymongo.errors import PyMongoError
from tabulate import tabulate
from dao.activity_log_dao import ActivityLogDAO
from dao.security_service_impl import NEXT_STAGE, SecurityServiceImpl
from exception.custom_exceptions import SecurityError, InvalidInput, RecordNotFound
from util.db_connection import DBConnection
from util.mongo_connection import get_database
from util.input_validator import clean, number

SCALE = "1 Low | 2 Medium | 3 High | 4 Critical"


def show(rows):
    if rows:
        print(
            tabulate(
                rows, headers="keys", tablefmt="simple", disable_numparse=True, maxcolwidths=34
            )
        )
    else:
        print("No records found.")


def ask_id(label):
    return number(input(label + " ID: "))


def level(label):
    print(SCALE)
    return number(input(label + ": "), 4)


def yes(prompt):
    answer = input(prompt + " [y/N] ").strip().lower()
    if answer not in ("", "y", "yes", "n", "no"):
        raise InvalidInput("Choose Y or N.")
    return answer in ("y", "yes")


class MainModule:
    def __init__(self, service):
        self.service = service

    def refresh(self):
        alerts = self.service.escalate_due()
        if alerts:
            print("Escalated critical incidents:", *alerts)
        try:
            self.service.flush_logs()
        except PyMongoError:
            print("MongoDB unavailable. Events remain queued in SQL Server for retry.")

    def menu(self, title, options):
        # Each screen repeats until the user chooses zero.
        while True:
            try:
                self.refresh()
                print("\n" + title.upper())
                print("-" * 40)
                for index, label in enumerate(options, 1):
                    print(f"{index}. {label}")
                if title == "Security Operations Manager":
                    print("0. Exit")
                else:
                    print("0. Back")

                choice = input("Choose: ").strip()
                if choice == "0":
                    return
                choice = number(choice, len(options))
                self.handle_choice(title, choice)
            except SecurityError as error:
                print("Please check:", error)
            except pyodbc.IntegrityError:
                print("Duplicate name, email or invalid relationship. Check the record.")
            except PyMongoError:
                print("Cannot read activity logs. Check the local MongoDB service.")
            except pyodbc.Error as error:
                print("SQL Server error. Check the database and connection.", error.args[0])
                if input("Press Enter to retry or 0 to leave: ").strip() == "0":
                    return

    def run(self):
        self.menu(
            "Security Operations Manager",
            [
                "Manage assets",
                "Record vulnerability",
                "View findings",
                "Manage incidents",
                "Manage analysts",
                "Manage remediation tasks",
                "View reports",
                "Activity logs",
            ],
        )

    def main_choice(self, choice):
        if choice == 1:
            self.menu("Assets", ["Add asset", "View assets", "Update asset", "Delete asset"])
        elif choice == 2:
            self.record()
        elif choice == 3:
            show(self.service.findings())
        elif choice == 4:
            self.menu(
                "Incidents",
                [
                    "Raise and assign incident",
                    "View incidents",
                    "Update incident or add action",
                    "View incident history",
                ],
            )
        elif choice == 5:
            self.menu("Analysts", ["Add analyst", "View analysts and workload"])
        elif choice == 6:
            self.menu("Remediation tasks", ["Create task", "View tasks", "Complete task"])
        elif choice == 7:
            print(SCALE)
            self.menu(
                "Reports",
                ["Open findings by severity", "Ten riskiest assets", "Open incidents per analyst"],
            )
        elif choice == 8:
            self.menu(
                "Activity logs (UTC)",
                [
                    "View all logs",
                    "Search by record ID",
                    "Filter by date range",
                    "Operation summary",
                ],
            )

    def handle_choice(self, title, choice):
        if title == "Security Operations Manager":
            self.main_choice(choice)
        elif title == "Assets":
            if choice == 1:
                self.save_asset()
            elif choice == 2:
                show(self.service.assets())
            elif choice == 3:
                self.save_asset(edit=True)
            elif choice == 4:
                self.delete()
        elif title == "Incidents":
            if choice == 1:
                self.raise_incident()
            elif choice == 2:
                show(self.service.incidents())
            elif choice == 3:
                self.update()
            elif choice == 4:
                incident_id = ask_id("Incident")
                show(self.service.history(incident_id))
        elif title == "Analysts":
            if choice == 1:
                self.add_analyst()
            else:
                show(self.service.analysts())
        elif title == "Remediation tasks":
            if choice == 1:
                self.create_task()
            elif choice == 2:
                show(self.service.tasks())
            elif choice == 3:
                self.complete()
        elif title == "Reports":
            show(self.service.report(choice))
        elif title == "Activity logs (UTC)":
            self.logs(choice)

    def logs(self, choice):
        audit = self.service.audit
        if choice == 1:
            show(audit.search())
        elif choice == 2:
            record_id = ask_id("Record")
            show(audit.search(record_id))
        elif choice == 3:
            start = input("Start YYYY-MM-DD: ")
            end = input("End YYYY-MM-DD: ")
            show(audit.search(dates=(start, end)))
        else:
            show(audit.counts())

    def save_asset(self, edit=False):
        key = None
        if edit:
            show(self.service.assets())
            key = ask_id("Asset")
        name = input("Asset name: ")
        criticality = level("Criticality")
        key = self.service.save_asset(name, criticality, key)
        print("Saved asset", key)

    def delete(self):
        show(self.service.assets())
        key = ask_id("Asset")
        if yes(f"Delete asset {key}?"):
            self.service.delete_asset(key)
            print("Asset deleted.")

    def record(self):
        show(self.service.assets())
        asset_id = ask_id("Asset")
        name = input("Vulnerability name: ")
        severity = level("Severity")
        finding = self.service.record_vulnerability(asset_id, name, severity)

        print("Vulnerability linked. Finding created.")
        show([finding])

    def add_analyst(self):
        name = input("Name: ")
        email = input("Email: ")
        analyst_id = self.service.add_analyst(name, email)
        print("Added analyst", analyst_id)

    def select_finding(self):
        rows = []
        for finding in self.service.findings():
            if finding["status"] == "Open":
                rows.append(finding)

        if not rows:
            raise InvalidInput("Record a vulnerability first.")
        show(rows)
        return ask_id("Finding")

    def raise_incident(self):
        key = self.select_finding()
        title = input("Title: ")
        priority = level("Priority")
        show(self.service.analysts())
        analyst_id = ask_id("Analyst")
        incident_id = self.service.raise_incident(key, title, priority, analyst_id)
        print("Assigned incident", incident_id)

    def update(self):
        rows = self.service.incidents()
        show(rows)
        key = ask_id("Incident")
        current = None
        for incident in rows:
            if incident["incident_id"] == key:
                current = incident["status"]
                break

        if current is None:
            raise RecordNotFound("Unknown incident.")
        if current == "Closed":
            raise InvalidInput("Closed incidents are read-only.")
        target = NEXT_STAGE[current]
        advance = yes(f"Advance from {current} to {target}?")
        owner = None
        if yes("Reassign to another analyst?"):
            show(self.service.analysts())
            owner = ask_id("Analyst")
        note = input("Action taken: ")
        if not advance:
            target = current
        self.service.update_incident(key, note, target, owner)

        print("Incident and action history updated.")

    def create_task(self):
        finding_id = self.select_finding()
        description = input("Task description: ")
        task_id = self.service.create_task(finding_id, description)
        print("Created task", task_id)

    def complete(self):
        show(self.service.tasks())
        fixed = self.service.complete_task(ask_id("Task"))
        if fixed:
            print("Task completed. Finding fixed.")
        else:
            print("Task completed. Other tasks remain open.")

    @staticmethod
    def main():
        database = None
        try:
            while True:
                try:
                    operator = clean(input("Operator name: "))
                    break
                except InvalidInput as error:
                    print(error)
            database = get_database()
            audit = ActivityLogDAO(database)
            service = SecurityServiceImpl(operator, audit)
            MainModule(service).run()
        except (KeyboardInterrupt, EOFError):
            print("\nSession ended.")
        except (pyodbc.Error, PyMongoError, KeyError, ValueError) as error:
            print("Check config/config.ini and run python -m util.check_setup.", error)
        finally:
            if database is not None:
                database.client.close()
            DBConnection.close()


if __name__ == "__main__":
    MainModule.main()
