from abc import ABC, abstractmethod


class SecurityService(ABC):

    @abstractmethod
    def flush_logs(self):
        pass

    @abstractmethod
    def assets(self):
        pass

    @abstractmethod
    def save_asset(self, name, criticality, asset_id=None):
        pass

    @abstractmethod
    def delete_asset(self, asset_id):
        pass

    @abstractmethod
    def record_vulnerability(self, asset_id, name, severity):
        pass

    @abstractmethod
    def findings(self):
        pass

    @abstractmethod
    def add_analyst(self, name, email):
        pass

    @abstractmethod
    def analysts(self):
        pass

    @abstractmethod
    def raise_incident(self, finding_id, title, priority, analyst_id):
        pass

    @abstractmethod
    def incidents(self):
        pass

    @abstractmethod
    def history(self, incident_id):
        pass

    @abstractmethod
    def escalate_due(self):
        pass

    @abstractmethod
    def update_incident(self, incident_id, note, status=None, analyst_id=None):
        pass

    @abstractmethod
    def create_task(self, finding_id, description):
        pass

    @abstractmethod
    def tasks(self):
        pass

    @abstractmethod
    def complete_task(self, task_id):
        pass

    @abstractmethod
    def report(self, report_id):
        pass
