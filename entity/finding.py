class Finding:
    def __init__(self, finding_id=None, asset_id=None, vulnerability_id=None, status=None):
        self._finding_id = finding_id
        self._asset_id = asset_id
        self._vulnerability_id = vulnerability_id
        self._status = status

    @property
    def finding_id(self):
        return self._finding_id

    @finding_id.setter
    def finding_id(self, value):
        self._finding_id = value

    @property
    def asset_id(self):
        return self._asset_id

    @asset_id.setter
    def asset_id(self, value):
        self._asset_id = value

    @property
    def vulnerability_id(self):
        return self._vulnerability_id

    @vulnerability_id.setter
    def vulnerability_id(self, value):
        self._vulnerability_id = value

    @property
    def status(self):
        return self._status

    @status.setter
    def status(self, value):
        self._status = value
