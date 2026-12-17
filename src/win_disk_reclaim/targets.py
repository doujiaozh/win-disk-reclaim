"""Whitelisted disk reclaim targets and safe filesystem helpers."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class Target:
    key: str
    name: str
    root: Path
    description: str
    risk: str
    requires_admin: bool = False
    file_patterns: Tuple[str, ...] = ()


@dataclass
class TargetStats:
    key: str
    name: str
    root: str
    files: int
    bytes_total: int
    errors: int
    exists: bool
    requires_admin: bool = False


def _env_path(name: str, fallback: str) -> Path:
    value = os.environ.get(name)
    return Path(value) if value else Path(fallback)


def is_admin() -> bool:
    if sys.platform != "win32":
        return False
    try:
        import ctypes

        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def get_targets() -> List[Target]:
    user_temp = _env_path("TEMP", str(Path.home() / "AppData" / "Local" / "Temp"))
    local_app = _env_path("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))
    system_root = _env_path("SystemRoot", "C:\\Windows")

    return [
        Target("user_temp", "User TEMP", user_temp, "Current user temporary files", "safe"),
        Target("windows_temp", "Windows Temp", system_root / "Temp", "System temporary files", "caution", True),
        Target("update_download", "Windows Update Download Cache", system_root / "SoftwareDistribution" / "Download", "Downloaded Windows Update packages", "caution", True),
        Target("thumb_cache", "Explorer Thumbnail/Icon Cache", local_app / "Microsoft" / "Windows" / "Explorer", "Only thumbcache_*.db and iconcache_*.db", "caution", False, ("thumbcache_*.db", "iconcache_*.db")),
        Target("recycle_bin", "Recycle Bin", Path("C:\\$Recycle.Bin"), "Recycle Bin storage (emptied via Shell API in v0.2)", "caution", True),
    ]


def is_protected_root(path: Path) -> bool:
    try:
        resolved = path.resolve()
    except OSError:
        return True
    parts = [p.lower() for p in resolved.parts]
    if len(parts) < 2:
        return True
    protected_anywhere = {"system32", "syswow64", "winsxs", "installer"}
    if any(part in protected_anywhere for part in parts):
        return True
    if len(parts) == 2 and parts[1] == "windows":
        return True
    if any(part in {"program files", "program files (x86)"} for part in parts):
        return True
    if len(parts) == 2 and parts[1] == "users":
        return True
    return False


def _match_patterns(name: str, patterns: Tuple[str, ...]) -> bool:
    if not patterns:
        return True
    import fnmatch

    return any(fnmatch.fnmatch(name.lower(), p.lower()) for p in patterns)


def walk_stats(root: Path, patterns: Tuple[str, ...] = ()) -> TargetStats:
    files = total = errors = 0
    if not root.exists():
        return TargetStats("", "", str(root), 0, 0, 0, False)
    stack: List[Path] = [root]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(str(current)) as it:
                for entry in it:
                    try:
                        if entry.is_symlink():
                            continue
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(Path(entry.path))
                        elif entry.is_file(follow_symlinks=False):
                            if _match_patterns(entry.name, patterns):
                                files += 1
                                total += entry.stat(follow_symlinks=False).st_size
                    except OSError:
                        errors += 1
        except OSError:
            errors += 1
    return TargetStats("", "", str(root), files, total, errors, True)


def scan_target(target: Target) -> TargetStats:
    stats = walk_stats(target.root, target.file_patterns)
    stats.key = target.key
    stats.name = target.name
    stats.requires_admin = target.requires_admin
    return stats


def empty_recycle_bin() -> Dict[str, int]:
    if sys.platform != "win32":
        return {"removed_files": 0, "removed_bytes": 0, "failed": 1, "supported": 0}
    try:
        import ctypes

        res = ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 0x1 | 0x2 | 0x4)
        if res == 0:
            return {"removed_files": -1, "removed_bytes": 0, "failed": 0, "supported": 1}
        return {"removed_files": 0, "removed_bytes": 0, "failed": 1, "supported": 1}
    except Exception:
        return {"removed_files": 0, "removed_bytes": 0, "failed": 1, "supported": 1}


def clean_target(target: Target) -> Dict[str, int]:
    if target.key == "recycle_bin":
        return empty_recycle_bin()
    if is_protected_root(target.root):
        raise ValueError("Refusing to clean protected path: {}".format(target.root))
    removed_files = removed_bytes = failed = 0
    if not target.root.exists():
        return {"removed_files": 0, "removed_bytes": 0, "failed": 0}
    dirs: List[Path] = []
    for dirpath, _dirnames, filenames in os.walk(str(target.root), topdown=False):
        p = Path(dirpath)
        if p != target.root:
            dirs.append(p)
        for name in filenames:
            if not _match_patterns(name, target.file_patterns):
                continue
            fp = p / name
            try:
                if fp.is_symlink():
                    continue
                size = fp.stat().st_size
                fp.unlink()
                removed_files += 1
                removed_bytes += size
            except OSError:
                failed += 1
    for d in dirs:
        try:
            if not any(d.iterdir()):
                d.rmdir()
        except OSError:
            pass
    return {"removed_files": removed_files, "removed_bytes": removed_bytes, "failed": failed}
