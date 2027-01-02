"""Command line interface for the offline planning tools."""
import argparse
import csv
import json
import sys
from pathlib import Path

from .continuity import shot_rows, validate

def spreadsheet_safe(value):
    """Escape text that could be interpreted as an executable CSV formula."""
    if isinstance(value, str) and (
        value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n"))
    ):
        return "'" + value
    return value

def load_plan(path: Path):
    return json.loads(
        path.read_text(encoding="utf-8-sig"),
        parse_constant=lambda value: (_ for _ in ()).throw(ValueError(f"Invalid JSON value: {value}")),
    )

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m film_director")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="Check timing and continuity")
    check.add_argument("plan", type=Path)
    check.add_argument("--json", action="store_true", dest="as_json")
    check.add_argument("--strict", action="store_true", help="Treat warnings as a failing exit status")
    export = sub.add_parser("export", help="Export the validated shot list as CSV")
    export.add_argument("plan", type=Path)
    export.add_argument("output", type=Path)
    args = parser.parse_args(argv)
    try:
        plan = load_plan(args.plan)
    except (OSError, UnicodeError, ValueError) as error:
        print(f"Cannot read plan: {error}", file=sys.stderr)
        return 2
    if args.command == "check":
        issues = validate(plan)
        errors = sum(i.severity == "ERROR" for i in issues)
        warnings = sum(i.severity == "WARN" for i in issues)
        if args.as_json:
            print(json.dumps({"errors": errors, "warnings": warnings, "issues": [i.to_dict() for i in issues]}, ensure_ascii=False, indent=2))
        else:
            for issue in issues:
                print(f"{issue.severity} {issue.code} [{issue.shot}]: {issue.message}")
            print(f"{errors} error(s), {warnings} warning(s).")
        return 1 if errors or (args.strict and warnings) else 0
    try:
        if args.output.resolve() == args.plan.resolve():
            raise ValueError("Output must not overwrite the input plan.")
        rows = shot_rows(plan)
        with args.output.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows({k: spreadsheet_safe(v) for k, v in row.items()} for row in rows)
        print(f"Exported {len(rows)} shots to {args.output}")
        return 0
    except (OSError, ValueError) as error:
        print(f"Cannot export: {error}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
