"""Command-line interface for win-disk-reclaim."""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from .targets import clean_target, get_targets, scan_target


def human_bytes(n: int) -> str:
    value = float(n)
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if value < 1024.0 or unit == "TB":
            return "{:.2f} {}".format(value, unit)
        value /= 1024.0
    return "{} B".format(n)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="win-disk-reclaim",
        description="Scan whitelisted Windows disk cleanup targets. Dry-run by default.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually delete files in whitelisted targets.",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Skip interactive confirmation when used with --apply.",
    )
    parser.add_argument(
        "--only",
        default="",
        help="Comma-separated target keys to process, e.g. user_temp,thumb_cache",
    )
    args = parser.parse_args(argv)

    targets = get_targets()
    if args.only:
        wanted = {x.strip() for x in args.only.split(",") if x.strip()}
        targets = [t for t in targets if t.key in wanted]

    if not targets:
        print("No matching targets.")
        return 1

    print("Mode: {}".format("APPLY" if args.apply else "DRY-RUN"))
    print("")
    results = []
    grand_total = 0
    for target in targets:
        stats = scan_target(target)
        grand_total += stats.bytes_total
        results.append(stats)
        print("[{}] {} ({})".format(target.key, target.name, target.risk))
        print("  path: {}".format(stats.root))
        print("  exists: {}".format(stats.exists))
        print("  files: {}  size: {}  errors: {}".format(
            stats.files, human_bytes(stats.bytes_total), stats.errors
        ))

    print("")
    print("Total reclaimable (dry-run): {}".format(human_bytes(grand_total)))

    if not args.apply:
        print("Dry-run only. Re-run with --apply to delete whitelisted files.")
        return 0

    if not args.yes:
        answer = input("Type YES to delete whitelisted files: ")
        if answer.strip() != "YES":
            print("Aborted.")
            return 1

    print("")
    print("Cleaning...")
    total_removed = 0
    total_failed = 0
    for target in targets:
        if target.key == "recycle_bin":
            print("[{}] skipped in v0.1 (scan only)".format(target.key))
            continue
        try:
            res = clean_target(target)
        except ValueError as exc:
            print("[{}] refused: {}".format(target.key, exc))
            continue
        total_removed += res["removed_bytes"]
        total_failed += res["failed"]
        print("[{}] removed {} files, {}, failed {}".format(
            target.key,
            res["removed_files"],
            human_bytes(res["removed_bytes"]),
            res["failed"],
        ))

    print("")
    print("Removed: {}  Failed files: {}".format(human_bytes(total_removed), total_failed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
