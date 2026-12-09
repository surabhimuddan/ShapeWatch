import argparse
import glob
import json
from pathlib import Path

from .core.comparator import compare
from .core.inference import infer_many
from .core.severity import LEVELS


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="drift")
    commands = parser.add_subparsers(dest="command", required=True)
    infer = commands.add_parser("infer")
    infer.add_argument("inputs", nargs="+")
    infer.add_argument("-o", "--output", required=True, type=Path)
    check = commands.add_parser("check")
    check.add_argument("baseline")
    check.add_argument("response")
    check.add_argument("--fail-on", choices=LEVELS, default="high")
    args = parser.parse_args(argv)
    try:
        if args.command == "infer":
            docs = []
            for pattern in args.inputs:
                matches = [pattern] if Path(pattern).is_file() else sorted(glob.glob(pattern))
                if not matches:
                    parser.error(f"No files matched {pattern}")
                docs.extend(read(path) for path in matches)
            args.output.write_text(json.dumps(infer_many(docs), indent=2), encoding="utf-8")
            return 0
        findings = compare(read(args.baseline), infer_many([read(args.response)]))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print("SEVERITY  CATEGORY               PATH")
    for finding in findings:
        print(f"{finding['severity']:8}  {finding['category']:21}  {finding['path_display']}")
    print(f"{len(findings)} finding(s)")
    return int(any(LEVELS.index(f["severity"]) >= LEVELS.index(args.fail_on) for f in findings))


if __name__ == "__main__":
    raise SystemExit(main())
