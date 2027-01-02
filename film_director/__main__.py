"""Command line interface for the offline planning tools."""
import argparse
import json
import sys
from pathlib import Path

from .continuity import validate
from .csv_export import make_csv, spreadsheet_safe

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
    editor = sub.add_parser("editor", help="Open the local visual shot editor")
    editor.add_argument("--port", type=int, default=0, help="Local port (0 selects a free port)")
    editor.add_argument("--no-browser", action="store_true", help="Print the local URL without opening it")
    args = parser.parse_args(argv)
    if args.command == "editor":
        if not 0 <= args.port <= 65535:
            parser.error("port must be between 0 and 65535")
        from .editor import run_editor
        return run_editor(args.port, not args.no_browser)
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
        content = make_csv(plan)
        args.output.write_bytes(content)
        print(f"Exported {len(plan['shots'])} shots to {args.output}")
        return 0
    except (OSError, ValueError) as error:
        print(f"Cannot export: {error}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
