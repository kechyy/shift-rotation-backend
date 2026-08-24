from enum import Enum


class DutyType(str, Enum):
    ONE_TO_ONE = "ONE_TO_ONE"
    FLOOR_WATCH = "FLOOR_WATCH"
    BREAK = "BREAK"


class ShiftType(str, Enum):
    DAY = "DAY"
    NIGHT = "NIGHT"


class RiskTier(str, Enum):
    """1:1 priority when staff is tight — MONITORED may drop to sensor-only coverage."""

    HIGH = "HIGH"
    MONITORED = "MONITORED"
