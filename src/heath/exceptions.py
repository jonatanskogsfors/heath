class HeathError(Exception):
    """Base exception for project"""


class LedgerParseError(HeathError):
    """Ledger file could not be parsed"""

    def __init__(self, *args, month_file, cause, **kwargs):
        super().__init__(*args, **kwargs)
        self.month_file = month_file
        self.cause = cause


class TimeError(HeathError):
    """Base exception for time related errors"""


class DayError(HeathError):
    """Base exception for Day"""


class DayInconsistencyError(DayError):
    """Inconsistent data in Day"""


class MonthError(HeathError):
    """Base exception for Month"""


class MonthPreviousDayNotCompletedError(MonthError):
    """Bad state for Month"""


class MonthDateInconsistencyError(MonthError):
    """Inconsistent data in Month"""


class ProjectError(HeathError):
    """Base exception for Projects"""


class ShiftError(HeathError):
    """Base exception for Shift"""


class ShiftConsistencyError(ShiftError):
    """Inconsistent data in Shift"""


class DateError(HeathError):
    """Base exception for dates"""


class DateInconsistencyError(DateError):
    """Bad state concerning dates"""


class UnknownProjectError(ProjectError):
    """Trying to use undefined project"""
