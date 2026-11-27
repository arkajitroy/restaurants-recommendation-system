from __future__ import annotations

from app.services.budget_guard import BudgetGuard


def test_budget_guard_enforces_cap() -> None:
    guard = BudgetGuard(monthly_cap=3)
    assert guard.can_spend(2)
    guard.record(2)
    assert guard.spent == 2
    assert guard.remaining == 1
    assert not guard.can_spend(2)
    assert guard.can_spend(1)


def test_budget_guard_ignores_zero_and_negative() -> None:
    guard = BudgetGuard(monthly_cap=5)
    guard.record(0)
    guard.record(-1)
    assert guard.spent == 0


def test_budget_guard_zero_cap_blocks_everything() -> None:
    guard = BudgetGuard(monthly_cap=0)
    assert not guard.can_spend(1)
    assert guard.remaining == 0
