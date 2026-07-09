"""Command line entry point for abiextract."""

import argparse
import json
import sys

from .abi import AbiError, event_topics, function_selectors, load_abi


def build_parser():
    parser = argparse.ArgumentParser(
        prog="abiextract",
        description="Print function selectors and event topics from an ABI JSON file.",
    )
    parser.add_argument("abi", help="path to the ABI document")
    parser.add_argument("--selectors", action="store_true", help="print 4-byte function selectors")
    parser.add_argument("--events", action="store_true", help="print 32-byte event topic hashes")
    parser.add_argument("--json", dest="as_json", action="store_true", help="emit a JSON report")
    parser.add_argument("--indent", type=int, default=2, help="indent width for --json output")
    return parser


def build_report(entries, want_selectors, want_events):
    report = {}
    if want_selectors:
        report["functions"] = function_selectors(entries)
    if want_events:
        report["events"] = event_topics(entries)
    return report


def render_text(report):
    lines = []
    for item in report.get("functions", []):
        lines.append(f"{item['selector']}  {item['signature']}")
    for item in report.get("events", []):
        lines.append(f"{item['topic']}  {item['signature']}")
    return "\n".join(lines)


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.selectors and not args.events:
        parser.error("pass --selectors, --events, or both")
    if args.indent < 0:
        parser.error("--indent must not be negative")
    try:
        entries = load_abi(args.abi)
    except AbiError as exc:
        print(f"abiextract: {exc}", file=sys.stderr)
        return 2
    report = build_report(entries, args.selectors, args.events)
    if args.as_json:
        print(json.dumps(report, indent=args.indent))
    else:
        text = render_text(report)
        if text:
            print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
