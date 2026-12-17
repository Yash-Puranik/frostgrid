class FrostGridError(Exception):
    """Base application error."""

class ValidationError(FrostGridError):
    pass

class NotFoundError(FrostGridError):
    pass

class ConflictError(FrostGridError):
    pass
