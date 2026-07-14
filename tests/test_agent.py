import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agent import QAOrchestrator
from app import validate_password

REQ = "Passwords must be at least 8 characters, contain a digit and an uppercase letter."


def test_pipeline_runs_end_to_end():
    report = QAOrchestrator(validate_password).run(REQ)
    assert len(report.results) >= 5


def test_pipeline_catches_the_planted_bug():
    # The app has an off-by-one on length: an exactly-8-char valid password is
    # wrongly rejected. The boundary check must catch it.
    report = QAOrchestrator(validate_password).run(REQ)
    assert report.failed, "Orchestrator should have found the off-by-one bug"
    assert any("exactly the minimum" in r.check.description.lower() for r in report.failed)


def test_fixed_app_passes_everything():
    # A corrected validator should pass all checks.
    def fixed(password):
        errors = []
        if len(password) < 8:
            errors.append("too short")
        if not any(c.isdigit() for c in password):
            errors.append("no digit")
        if not any(c.isupper() for c in password):
            errors.append("no upper")
        return (len(errors) == 0, errors)

    report = QAOrchestrator(fixed).run(REQ)
    assert not report.failed
