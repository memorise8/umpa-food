from typing import Final, Literal

WEEKS_PER_MONTH: Final = 4


class StoredPlanningPeriodError(Exception):
    __slots__ = ("day_count",)

    def __init__(self, day_count: int) -> None:
        self.day_count = day_count
        super().__init__(day_count)

    def __str__(self) -> str:
        return f"stored meal plan has unsupported day count {self.day_count}"


def period_weeks(day_count: int) -> Literal[1, 4]:
    match day_count:
        case 7:
            return 1
        case 28:
            return 4
        case unsupported:
            raise StoredPlanningPeriodError(unsupported)
