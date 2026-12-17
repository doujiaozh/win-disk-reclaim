"""Report formatting for scan and clean results."""

from __future__ import annotations

import json
from typing import Dict, List


def human_bytes(n: int) -> str:
    value = float(n)
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if value < 1024.0 or unit == "TB":
            return "{:.2f} {}".format(value, unit)
        value /= 1024.0
    return "{} B".format(n)


def format_text(mode, admin, stats_list, clean_results, total_bytes):
    lines = ["Mode: {}".format(mode), "Admin: {}".format("yes" if admin else "no"), ""]
    for item in stats_list:
        lines.append("[{}] {} ({}){}".format(
            item["key"], item["name"], item["risk"],
            " [admin required]" if item.get("requires_admin") else "",
        ))
        lines.append("  path: {}".format(item["root"]))
        lines.append("  exists: {}".format(item["exists"]))
        lines.append("  files: {}  size: {}  errors: {}".format(
            item["files"], human_bytes(int(item["bytes_total"])), item["errors"]
        ))
    lines.append("")
    lines.append("Total reclaimable: {}".format(human_bytes(total_bytes)))
    if clean_results:
        lines.append("")
        lines.append("Cleaning results:")
        for res in clean_results:
            lines.append("[{}] {} -> removed={} bytes={} failed={} note={}".format(
                res["key"], res["status"], res["removed_files"],
                human_bytes(int(res["removed_bytes"])), res["failed"], res.get("note", "")
            ))
    return "\n".join(lines)


def format_json(mode, admin, stats_list, clean_results, total_bytes):
    return json.dumps({
        "mode": mode,
        "is_admin": admin,
        "total_reclaimable_bytes": total_bytes,
        "targets": stats_list,
        "clean_results": clean_results,
    }, indent=2, ensure_ascii=False)


def format_markdown(mode, admin, stats_list, clean_results, total_bytes):
    lines = [
        "# Disk Reclaim Report", "",
        "- Mode: `{}`".format(mode),
        "- Admin: `{}`".format("yes" if admin else "no"),
        "- Total reclaimable: `{}`".format(human_bytes(total_bytes)),
        "", "## Targets", "",
        "| Key | Name | Risk | Exists | Files | Size | Errors | Admin Required |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for item in stats_list:
        lines.append("| {} | {} | {} | {} | {} | {} | {} | {} |".format(
            item["key"], item["name"], item["risk"], item["exists"], item["files"],
            human_bytes(int(item["bytes_total"])), item["errors"],
            "yes" if item.get("requires_admin") else "no",
        ))
    if clean_results:
        lines.extend([
            "", "## Cleaning Results", "",
            "| Key | Status | Removed Files | Removed Bytes | Failed | Note |",
            "| --- | --- | --- | --- | --- | --- |",
        ])
        for res in clean_results:
            lines.append("| {} | {} | {} | {} | {} | {} |".format(
                res["key"], res["status"], res["removed_files"],
                human_bytes(int(res["removed_bytes"])), res["failed"], res.get("note", "")
            ))
    return "\n".join(lines) + "\n"
