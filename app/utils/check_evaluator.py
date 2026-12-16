import re
from decimal import Decimal, InvalidOperation

from app.schemas.draft import Check, CheckOperator
from app.schemas.exchange import CheckResult, SendResult

from .response_values import ResponseValues


class CheckEvaluator:
    """Decides whether a response meets a check."""

    _NUMBER = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?", re.ASCII)

    @staticmethod
    def label(check: Check, expected: str) -> str:
        subject = " ".join(filter(None, [check.source.value, check.property.strip()]))
        operator = check.operator.value.replace("_", " ")
        if check.operator in (CheckOperator.EXISTS, CheckOperator.NOT_EXISTS):
            return f"{subject} {operator}"
        return f"{subject} {operator} {expected}"

    @staticmethod
    def evaluate(check: Check, expected: str, result: SendResult) -> CheckResult:
        label = CheckEvaluator.label(check, expected)
        try:
            actual = ResponseValues.read(result, check.source, check.property)
        except LookupError as error:
            # Without any response, nothing can be said to be absent either.
            absent = (
                check.operator is CheckOperator.NOT_EXISTS
                and result.response is not None
            )
            return CheckResult(label=label, passed=absent, actual=str(error.args[0]))
        try:
            passed = CheckEvaluator.compare(check.operator, actual, expected)
        except re.error as error:
            return CheckResult(
                label=label, passed=False, actual=f"Invalid pattern: {error}"
            )
        return CheckResult(label=label, passed=passed, actual=actual[:500])

    @staticmethod
    def compare(operator: CheckOperator, actual: str, expected: str) -> bool:
        match operator:
            case CheckOperator.EXISTS:
                return True
            case CheckOperator.NOT_EXISTS:
                return False
            case CheckOperator.EQUALS:
                return CheckEvaluator.same(actual, expected)
            case CheckOperator.NOT_EQUALS:
                return not CheckEvaluator.same(actual, expected)
            case CheckOperator.CONTAINS:
                return expected in actual
            case CheckOperator.NOT_CONTAINS:
                return expected not in actual
            case CheckOperator.MATCHES:
                return re.search(expected, actual) is not None
            case CheckOperator.LESS_THAN | CheckOperator.GREATER_THAN:
                left = CheckEvaluator.number(actual)
                right = CheckEvaluator.number(expected)
                if left is None or right is None:
                    return False
                if operator is CheckOperator.LESS_THAN:
                    return left < right
                return left > right

    @staticmethod
    def same(actual: str, expected: str) -> bool:
        """Equal as text, or as numbers (``1.0`` and ``1``)."""
        if actual == expected:
            return True
        left = CheckEvaluator.number(actual)
        return left is not None and left == CheckEvaluator.number(expected)

    @staticmethod
    def number(text: str) -> Decimal | None:
        """Exact, so that long ids with a small difference are not the same."""
        text = text.strip()
        if not CheckEvaluator._NUMBER.fullmatch(text):
            return None
        try:
            return Decimal(text)
        except InvalidOperation:
            return None
