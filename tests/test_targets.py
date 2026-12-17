from pathlib import Path

from win_disk_reclaim.targets import (
    Target,
    clean_target,
    is_protected_root,
    walk_stats,
)


def test_is_protected_root(tmp_path):
    system32 = tmp_path / "Windows" / "System32"
    assert is_protected_root(system32)
    program_files = tmp_path / "Program Files"
    assert is_protected_root(program_files)
    temp_dir = tmp_path / "Users" / "user" / "AppData" / "Local" / "Temp"
    assert not is_protected_root(temp_dir)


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

    target = Target(
        key="test",
        name="test",
        root=tmp_path,
        description="test",
        risk="safe",
        file_patterns=("thumbcache_*.db",),
    )
    res = clean_target(target)
    assert res["removed_files"] == 1
    assert (tmp_path / "keep.txt").exists()
    assert not (tmp_path / "thumbcache_1.db").exists()
