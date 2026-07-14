"""
End-to-End QA Orchestrator
=========================
The capstone. A single agent that runs the whole QA loop:

    requirement ─► PLAN checks ─► GENERATE executable tests ─► RUN ─► REPORT

This is the pattern behind "agentic" QA: a planner decides *what* to verify, a
generator turns each item into something *executable*, a runner executes against
the real app, and a reporter consolidates the outcome — including any bugs found.

It tests the sample app in app.py, which hides one off-by-one bug. Watch the
pipeline catch it without anyone writing that specific test by hand.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from typing import Callable, List, Any

from llm_client import LLMClient

PLAN_PROMPT = """You are a QA lead planning verification for a password rule. \
Given the requirement, list concrete checks. Each check has:
- description: what it verifies
- password: the exact input string to try
- expect_valid: true if that password SHOULD be accepted, false if rejected
Cover the happy path, each rule violated in isolation, and the length boundary \
(exactly at the minimum, and one below). Return JSON: {"checks": [ ... ]}."""


@dataclass
class Check:
    description: str
    password: str
    expect_valid: bool


@dataclass
class CheckResult:
    check: Check
    actual_valid: bool
    passed: bool
    detail: str = ""

    def to_dict(self) -> dict:
        d = asdict(self)
        d["check"] = asdict(self.check)
        return d


@dataclass
class QAReport:
    requirement: str
    results: List[CheckResult] = field(default_factory=list)

    @property
    def passed(self):
        return [r for r in self.results if r.passed]

    @property
    def failed(self):
        return [r for r in self.results if not r.passed]

    def to_dict(self) -> dict:
        return {"requirement": self.requirement, "total": len(self.results),
                "passed": len(self.passed), "failed": len(self.failed),
                "results": [r.to_dict() for r in self.results]}

    def to_markdown(self) -> str:
        status = "✅ ALL CHECKS PASSED" if not self.failed else f"❌ {len(self.failed)} CHECK(S) FAILED"
        lines = [f"# End-to-End QA Report\n", f"> **Requirement:** {self.requirement}\n",
                 f"**Result:** {status}  ({len(self.passed)}/{len(self.results)} passed)\n"]
        if self.failed:
            lines.append("## ❌ Failures (bugs found)\n")
            for r in self.failed:
                lines.append(f"### {r.check.description}")
                lines.append(f"- **Input:** `{r.check.password!r}`")
                lines.append(f"- **Expected valid:** {r.check.expect_valid}  |  "
                             f"**Actual valid:** {r.actual_valid}")
                lines.append(f"- **Note:** {r.detail}\n")
        lines.append("## Full check log\n")
        for r in self.results:
            mark = "✓" if r.passed else "✗"
            lines.append(f"- {mark} {r.check.description} "
                         f"(`{r.check.password!r}` → expected "
                         f"{'valid' if r.check.expect_valid else 'invalid'})")
        return "\n".join(lines)


class QAOrchestrator:
    """Runs plan -> generate -> run -> report against a validator callable that
    returns (is_valid, errors)."""

    def __init__(self, validator: Callable[[str], Any], client: LLMClient | None = None):
        self.validator = validator
        self.client = client or LLMClient(mock_handler=_mock_handler)

    def run(self, requirement: str) -> QAReport:
        checks = self._plan(requirement)              # 1. PLAN
        report = QAReport(requirement=requirement)
        for check in checks:                          # 2+3. GENERATE + RUN
            report.results.append(self._execute(check))
        return report                                 # 4. REPORT

    def _plan(self, requirement: str) -> List[Check]:
        data, _ = self.client.complete_json(PLAN_PROMPT, f"Requirement:\n{requirement}")
        raw = data.get("checks", []) if isinstance(data, dict) else []
        checks = []
        for c in raw:
            if "password" not in c:
                continue
            checks.append(Check(
                description=c.get("description", "check"),
                password=str(c["password"]),
                expect_valid=bool(c.get("expect_valid", False)),
            ))
        if not checks:
            raise ValueError("Planner produced no runnable checks.")
        return checks

    def _execute(self, check: Check) -> CheckResult:
        try:
            is_valid, errors = self.validator(check.password)
        except Exception as e:
            return CheckResult(check, actual_valid=False, passed=False,
                               detail=f"Validator crashed: {type(e).__name__}: {e}")
        passed = (is_valid == check.expect_valid)
        detail = "" if passed else (
            "The app accepted input that should be rejected." if is_valid
            else f"The app rejected valid input. Reported errors: {errors}")
        return CheckResult(check, actual_valid=is_valid, passed=passed, detail=detail)


# --- offline mock: a competent QA plan for the password requirement -----------

def _mock_handler(system: str, user: str) -> str:
    checks = [
        {"description": "Happy path: meets all rules, well over minimum length",
         "password": "Abcdefg1x", "expect_valid": True},
        {"description": "Boundary: exactly the minimum length (8) with all rules met",
         "password": "Abcdef1x", "expect_valid": True},
        {"description": "Boundary: one below minimum length (7)",
         "password": "Abcde1x", "expect_valid": False},
        {"description": "Missing digit",
         "password": "Abcdefghx", "expect_valid": False},
        {"description": "Missing uppercase letter",
         "password": "abcdefg1x", "expect_valid": False},
        {"description": "Empty password",
         "password": "", "expect_valid": False},
    ]
    return json.dumps({"checks": checks})
