class Asset:
    def __init__(self, asset_id=None, name=None, criticality=None):
        self._asset_id = asset_id
        self._name = name
        self._criticality = criticality

    @property
    def asset_id(self):
        return self._asset_id

    @asset_id.setter
    def asset_id(self, value):
        self._asset_id = value

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        self._name = value

    @property
    def criticality(self):
        return self._criticality

    @criticality.setter
    def criticality(self, value):
        self._criticality = value
