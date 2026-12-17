"""Command-line interface for win-disk-reclaim."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Dict, List, Optional

from .report import format_json, format_markdown, format_text
from .targets import clean_target, get_targets, is_admin, scan_target


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="win-disk-reclaim",
        description="Scan whitelisted Windows disk cleanup targets. Dry-run by default.",
    )
    parser.add_argument("--apply", action="store_true", help="Delete whitelisted targets.")
    parser.add_argument("--yes", action="store_true", help="Skip confirmation with --apply.")
    parser.add_argument("--only", default="", help="Comma-separated target keys.")
    parser.add_argument("--format", choices=["text", "json", "markdown"], default="text")
    parser.add_argument("--output", help="Write report to file")
    args = parser.parse_args(argv)

    targets = get_targets()
    if args.only:
        wanted = {x.strip() for x in args.only.split(",") if x.strip()}
        targets = [t for t in targets if t.key in wanted]
    if not targets:
        print("No matching targets.")
        return 1

    admin = is_admin()
    stats_list: List[Dict[str, object]] = []
    grand_total = 0
    for target in targets:
        stats = scan_target(target)
        grand_total += stats.bytes_total
        stats_list.append({
            "key": stats.key, "name": stats.name, "root": stats.root,
            "files": stats.files, "bytes_total": stats.bytes_total,
            "errors": stats.errors, "exists": stats.exists,
            "risk": target.risk, "requires_admin": target.requires_admin,
        })

    mode = "APPLY" if args.apply else "DRY-RUN"
    clean_results: List[Dict[str, object]] = []

    if args.apply:
        if not args.yes:
            answer = input("Type YES to delete whitelisted targets: ")
            if answer.strip() != "YES":
                print("Aborted.")
                return 1
        for target in targets:
            if target.requires_admin and not admin and target.key != "recycle_bin":
                clean_results.append({
                    "key": target.key, "status": "skipped",
                    "removed_files": 0, "removed_bytes": 0, "failed": 0,
                    "note": "requires admin",
                })
                continue
            try:
                res = clean_target(target)
            except ValueError as exc:
                clean_results.append({
                    "key": target.key, "status": "refused",
                    "removed_files": 0, "removed_bytes": 0, "failed": 0,
                    "note": str(exc),
                })
                continue
            status = "ok" if res["failed"] == 0 else "partial"
            note = ""
            if target.key == "recycle_bin" and not res.get("supported", 1):
                status = "unsupported"
                note = "shell recycle bin API unavailable"
            clean_results.append({
                "key": target.key, "status": status,
                "removed_files": res["removed_files"],
                "removed_bytes": res["removed_bytes"],
                "failed": res["failed"], "note": note,
            })

    if args.format == "json":
        payload = format_json(mode, admin, stats_list, clean_results, grand_total)
    elif args.format == "markdown":
        payload = format_markdown(mode, admin, stats_list, clean_results, grand_total)
    else:
        payload = format_text(mode, admin, stats_list, clean_results, grand_total)

    if args.output:
        Path(args.output).write_text(payload, encoding="utf-8")
        print("Wrote report to {}".format(args.output))
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
