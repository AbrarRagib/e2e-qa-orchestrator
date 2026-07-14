# 10 · End-to-End QA Orchestrator (Capstone)

The finale ties the whole collection together. A single agent runs the entire QA
loop end to end:

```
requirement ─► PLAN checks ─► GENERATE executable tests ─► RUN ─► REPORT
```

It tests the sample app in `app.py`, which hides one subtle, realistic bug — an
off-by-one on the password length check. Nobody writes a test that says "check
exactly 8 characters"... except the planner, which knows to probe boundaries. So
the pipeline catches a bug a human might have missed.

```bash
python main.py
```

```
**Result:** ❌ 1 CHECK(S) FAILED  (5/6 passed)

## ❌ Failures (bugs found)
### Boundary: exactly the minimum length (8) with all rules met
- Input: 'Abcdef1x'
- Expected valid: True  |  Actual valid: False
- Note: The app rejected valid input.
```

It even exits non-zero when checks fail, so it drops straight into a CI pipeline.

---

## Why it matters (the QA lesson)

- **This is what "agentic QA" actually means** — not one clever prompt, but a
  *pipeline* of small, reliable stages: a planner that decides what to verify, a
  generator that makes it executable, a runner that runs it against the real
  system, and a reporter that consolidates results. Each stage is simple; the
  power is in the composition.
- **Boundaries are where bugs hide.** The planted bug lives at exactly the minimum
  length — the classic off-by-one. A good plan always probes *at* the limit and
  *one step past* it. That single discipline catches a huge share of real defects.
- **A QA tool must have a verdict and an exit code.** Green/red and a non-zero
  exit are what let this run unattended in CI. A report nobody acts on is wasted.

---

## How it works

```
requirement ──► planner (model/mock) ──► [Check(description, password, expect_valid), ...]
                                              │
                            for each check: run validator(password)
                                              │
                        compare actual validity vs expected
                                              │
                          QAReport: pass/fail + bugs + full log  (exit 0/1)
```

- `app.py` — the sample system under test (with the planted bug).
- `agent.py` — the orchestrator: plan → generate → run → report.

This capstone reuses ideas from earlier projects: planning checks echoes
**01 · Test Case Generator**, executable verification echoes **03 · API Test
Generator**, and the pass/fail triage echoes **08 · Test Failure Analyzer**.

## Test it

```bash
pytest
```

Verifies the pipeline runs end to end, catches the planted off-by-one bug, and
goes fully green against a corrected validator.

---

## Extend it

- Point the orchestrator at your own `validator(input) -> (bool, errors)` and
  write the requirement — the planner adapts.
- Add a second stage that, on failure, drafts a bug report (reuse **07 · Bug
  Triage Agent**).
- Generate real Selenium/API tests instead of in-process checks (reuse **02** and
  **03**) for true end-to-end coverage.

Part of the [SQA AI Agents](../README.md) learning collection.
