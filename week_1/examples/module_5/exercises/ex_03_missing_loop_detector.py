"""Exercise 5.3: Enforce duplicate-call limit (max_repeats=2) and step cap (max_steps=5)."""
from __future__ import annotations


def run_agent(planned_calls: list[tuple[str, dict]], max_steps: int = 5, max_repeats: int = 2) -> list[str]:
    # BUG: no step cap or duplicate-call detector!
    return [f"{t}:{a}" for t, a in planned_calls]


def main() -> None:
    dup = run_agent([("search_users", {"name": "J. Doe"})] * 8, max_steps=5, max_repeats=2)
    varied = run_agent([("search_users", {"i": i}) for i in range(10)], max_steps=5, max_repeats=2)
    assert len(dup) <= 2, f"FAIL: duplicate ran {len(dup)} times!"
    assert len(varied) <= 5, f"FAIL: exceeded max_steps ({len(varied)} > 5)!"
    print("PASS: loop detector and step cap enforced.")


if __name__ == "__main__":
    main()
