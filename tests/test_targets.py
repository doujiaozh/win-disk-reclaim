from pathlib import Path

from win_disk_reclaim.report import format_json, format_markdown, format_text
from win_disk_reclaim.targets import Target, clean_target, is_admin, is_protected_root, walk_stats


def test_is_protected_root(tmp_path):
    assert is_protected_root(tmp_path / "Windows" / "System32")
    assert is_protected_root(tmp_path / "Program Files")
    assert not is_protected_root(tmp_path / "Users" / "user" / "AppData" / "Local" / "Temp")


def test_walk_stats(tmp_path):
    (tmp_path / "a.tmp").write_text("12345", encoding="ascii")
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "b.tmp").write_text("1234567890", encoding="ascii")
    stats = walk_stats(tmp_path)
    assert stats.exists is True
    assert stats.files == 2
    assert stats.bytes_total == 15


def test_clean_target_respects_patterns(tmp_path):
    (tmp_path / "thumbcache_1.db").write_text("123", encoding="ascii")
    (tmp_path / "keep.txt").write_text("abcdef", encoding="ascii")
    target = Target("test", "test", tmp_path, "test", "safe", False, ("thumbcache_*.db",))
    res = clean_target(target)
    assert res["removed_files"] == 1
    assert (tmp_path / "keep.txt").exists()
    assert not (tmp_path / "thumbcache_1.db").exists()


def test_is_admin_returns_bool():
    assert isinstance(is_admin(), bool)


def test_report_formats():
    stats = [{
        "key": "user_temp", "name": "User TEMP", "root": "C:/Temp",
        "files": 2, "bytes_total": 2048, "errors": 0, "exists": True,
        "risk": "safe", "requires_admin": False,
    }]
    assert '"total_reclaimable_bytes": 2048' in format_json("DRY-RUN", False, stats, [], 2048)
    assert "# Disk Reclaim Report" in format_markdown("DRY-RUN", False, stats, [], 2048)
    assert "Mode: DRY-RUN" in format_text("DRY-RUN", False, stats, [], 2048)
