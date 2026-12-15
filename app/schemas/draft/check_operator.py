from enum import StrEnum


class CheckOperator(StrEnum):
    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    MATCHES = "matches"
    LESS_THAN = "less_than"
    GREATER_THAN = "greater_than"
    EXISTS = "exists"
    NOT_EXISTS = "not_exists"
