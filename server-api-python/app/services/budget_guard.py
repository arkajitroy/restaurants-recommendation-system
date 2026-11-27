"""In-memory Tavily credit guard.

Phase 1 scope: process-local counters that prevent a runaway loop from burning
the monthly quota. Phase 3 adds persistence, a hard 90% cutoff and a
"cached results only" response mode.
"""

from __future__ import annotations

import threading
from datetime import UTC, datetime

import structlog

log = structlog.get_logger(__name__)


class BudgetGuard:
    def __init__(self, monthly_cap: int) -> None:
        self._monthly_cap = max(0, monthly_cap)
        self._spent = 0
        self._month = self._current_month()
        self._lock = threading.Lock()

    @staticmethod
    def _current_month() -> str:
        return datetime.now(UTC).strftime("%Y-%m")

    def _rollover_if_needed(self) -> None:
        month = self._current_month()
        if month != self._month:
            log.info("budget.month_rollover", previous=self._month, spent=self._spent)
            self._month = month
            self._spent = 0

    @property
    def spent(self) -> int:
        with self._lock:
            self._rollover_if_needed()
            return self._spent

    @property
    def remaining(self) -> int:
        return max(0, self._monthly_cap - self.spent)

    def can_spend(self, credits: int = 1) -> bool:
        if credits <= 0:
            return True
        return self.spent + credits <= self._monthly_cap

    def record(self, credits: int) -> None:
        if credits <= 0:
            return
        with self._lock:
            self._rollover_if_needed()
            self._spent += credits
            log.info("budget.recorded", credits=credits, spent=self._spent, cap=self._monthly_cap)
