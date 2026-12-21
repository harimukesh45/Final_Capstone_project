class SecurityError(Exception):
    def __init__(self, message="A security operation error occurred."):
        super().__init__(message)


class InvalidInput(SecurityError):
    def __init__(self, message="Invalid input. Please enter a valid value."):
        super().__init__(message)


class RecordNotFound(SecurityError):
    def __init__(self, message="The requested record does not exist."):
        super().__init__(message)


class DuplicateFinding(SecurityError):
    def __init__(self, message="This vulnerability is already linked to the asset."):
        super().__init__(message)


class PendingTasks(SecurityError):
    def __init__(self, message="Complete all pending remediation tasks before closing the incident."):
        super().__init__(message)


class AnalystFull(SecurityError):
    def __init__(self, message="Analyst already has five open incidents."):
        super().__init__(message)


class EscalationRequired(SecurityError):
    def __init__(self, message="Critical incident has exceeded the 15-minute acknowledgement limit."):
        super().__init__(message)


class InvalidTransition(SecurityError):
    def __init__(self, message="Invalid incident status transition."):
        super().__init__(message)