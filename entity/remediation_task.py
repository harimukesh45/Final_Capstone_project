class RemediationTask:
    def __init__(self, task_id=None, finding_id=None, description=None, status=None):
        self._task_id = task_id
        self._finding_id = finding_id
        self._description = description
        self._status = status

    @property
    def task_id(self):
        return self._task_id

    @task_id.setter
    def task_id(self, value):
        self._task_id = value

    @property
    def finding_id(self):
        return self._finding_id

    @finding_id.setter
    def finding_id(self, value):
        self._finding_id = value

    @property
    def description(self):
        return self._description

    @description.setter
    def description(self, value):
        self._description = value

    @property
    def status(self):
        return self._status

    @status.setter
    def status(self, value):
        self._status = value
