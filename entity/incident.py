class Incident:
    def __init__(
        self,
        incident_id=None,
        finding_id=None,
        analyst_id=None,
        title=None,
        priority=None,
        status=None,
        created_at=None,
        acknowledged_at=None,
        escalated=None,
    ):
        self._incident_id = incident_id
        self._finding_id = finding_id
        self._analyst_id = analyst_id
        self._title = title
        self._priority = priority
        self._status = status
        self._created_at = created_at
        self._acknowledged_at = acknowledged_at
        self._escalated = escalated

    @property
    def incident_id(self):
        return self._incident_id

    @incident_id.setter
    def incident_id(self, value):
        self._incident_id = value

    @property
    def finding_id(self):
        return self._finding_id

    @finding_id.setter
    def finding_id(self, value):
        self._finding_id = value

    @property
    def analyst_id(self):
        return self._analyst_id

    @analyst_id.setter
    def analyst_id(self, value):
        self._analyst_id = value

    @property
    def title(self):
        return self._title

    @title.setter
    def title(self, value):
        self._title = value

    @property
    def priority(self):
        return self._priority

    @priority.setter
    def priority(self, value):
        self._priority = value

    @property
    def status(self):
        return self._status

    @status.setter
    def status(self, value):
        self._status = value

    @property
    def created_at(self):
        return self._created_at

    @created_at.setter
    def created_at(self, value):
        self._created_at = value

    @property
    def acknowledged_at(self):
        return self._acknowledged_at

    @acknowledged_at.setter
    def acknowledged_at(self, value):
        self._acknowledged_at = value

    @property
    def escalated(self):
        return self._escalated

    @escalated.setter
    def escalated(self, value):
        self._escalated = value
