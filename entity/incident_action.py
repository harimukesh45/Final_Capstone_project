class IncidentAction:
    def __init__(
        self,
        action_id=None,
        incident_id=None,
        analyst_id=None,
        operator_name=None,
        note=None,
        acted_at=None,
    ):
        self._action_id = action_id
        self._incident_id = incident_id
        self._analyst_id = analyst_id
        self._operator_name = operator_name
        self._note = note
        self._acted_at = acted_at

    @property
    def action_id(self):
        return self._action_id

    @action_id.setter
    def action_id(self, value):
        self._action_id = value

    @property
    def incident_id(self):
        return self._incident_id

    @incident_id.setter
    def incident_id(self, value):
        self._incident_id = value

    @property
    def analyst_id(self):
        return self._analyst_id

    @analyst_id.setter
    def analyst_id(self, value):
        self._analyst_id = value

    @property
    def operator_name(self):
        return self._operator_name

    @operator_name.setter
    def operator_name(self, value):
        self._operator_name = value

    @property
    def note(self):
        return self._note

    @note.setter
    def note(self, value):
        self._note = value

    @property
    def acted_at(self):
        return self._acted_at

    @acted_at.setter
    def acted_at(self, value):
        self._acted_at = value
