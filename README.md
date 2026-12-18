# 真·一键有效清理C盘（安全白名单版）

项目仓库名：`win-disk-reclaim`

> 默认只扫描，不删除。删除必须显式使用 `--apply`，并二次确认。

## 安全边界

- 当前用户 `%TEMP%`
- `C:\Windows\Temp`（需要管理员）
- `C:\Windows\SoftwareDistribution\Download`（需要管理员）
- Explorer `thumbcache_*.db` / `iconcache_*.db`
- 回收站：v0.2 `--apply` 时通过 Shell API `SHEmptyRecycleBinW` 清空

绝不自动处理：`System32`、`WinSxS`、`Installer`、`Program Files`、用户文档等。

## 安装

    python -m pip install -e ".[dev]"

## 使用

默认干跑：

    win-disk-reclaim
    win-disk-reclaim --only user_temp,thumb_cache

报告格式：

    win-disk-reclaim --format json
    win-disk-reclaim --format markdown --output reclaim.md

确认后清理：

    win-disk-reclaim --apply
    win-disk-reclaim --apply --yes

## 测试

    python -m pytest -q

## 许可证

Apache-2.0

## Z Universe

- [Z-OS](https://github.com/doujiaozh/Z-OS) — from-scratch x86_64 64-bit OS
- [Z-Lang](https://github.com/doujiaozh/Z-Lang) — self-hosting compiler
- [GhostGPU](https://github.com/doujiaozh/GhostGPU) — pure Verilog RTL GPU
- [RISC-V-Emu](https://github.com/doujiaozh/RISC-V-Emu) — RV32 interpreter + JIT emulator
- [gpu-portability-kit](https://github.com/doujiaozh/gpu-portability-kit) — GPU portability scanner with SARIF
- [win-disk-reclaim](https://github.com/doujiaozh/win-disk-reclaim) — whitelist disk scanner

