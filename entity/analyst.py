class Analyst:
    def __init__(self, analyst_id=None, name=None, email=None):
        self._analyst_id = analyst_id
        self._name = name
        self._email = email

    @property
    def analyst_id(self):
        return self._analyst_id

    @analyst_id.setter
    def analyst_id(self, value):
        self._analyst_id = value

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        self._name = value

    @property
    def email(self):
        return self._email

    @email.setter
    def email(self, value):
        self._email = value
