"""CLI for the End-to-End QA Orchestrator.

Runs the full plan -> generate -> run -> report loop against the sample app.

Usage:
    python main.py
    python main.py --file examples/requirement.txt --format json --out output/qa_report
"""
import argparse, json, sys
from agent import QAOrchestrator
from llm_client import LLMClient
from app import validate_password


def main():
    p = argparse.ArgumentParser(description="End-to-end QA: requirement -> plan -> run -> report.")
    p.add_argument("--file", help="Requirement file (defaults to examples/requirement.txt)")
    p.add_argument("--format", choices=["md", "json"], default="md")
    p.add_argument("--out", help="Write to output/<name>.<ext> instead of stdout")
    args = p.parse_args()

    path = args.file or "examples/requirement.txt"
    requirement = open(path, encoding="utf-8").read().strip()

    client = LLMClient()
    orch = QAOrchestrator(validate_password, client=client if client.live else None)
    report = orch.run(requirement)

    rendered = report.to_markdown() if args.format == "md" else json.dumps(report.to_dict(), indent=2)
    if args.out:
        ext = "md" if args.format == "md" else "json"
        with open(f"{args.out}.{ext}", "w", encoding="utf-8") as f:
            f.write(rendered)
        print(f"QA report ({len(report.passed)}/{len(report.results)} passed) -> {args.out}.{ext}")
    else:
        print(rendered)

    mode = "live model" if orch.client.live else "offline mock"
    code = 0 if not report.failed else 1
    print(f"\n[{len(report.passed)}/{len(report.results)} checks passed, via {mode}]", file=sys.stderr)
    sys.exit(code)  # non-zero exit on failures — CI-friendly


if __name__ == "__main__":
    main()
