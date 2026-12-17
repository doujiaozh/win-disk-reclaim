# 真·一键有效清理C盘（安全白名单版）

项目仓库名：`win-disk-reclaim`

> 默认只扫描，不删除。删除必须显式使用 `--apply`，并二次确认。

## 安全边界

只处理白名单路径：

- 当前用户 `%TEMP%`
- `C:\Windows\Temp`（需要管理员权限）
- `C:\Windows\SoftwareDistribution\Download`（需要管理员权限）
- Explorer 的 `thumbcache_*.db` / `iconcache_*.db`
- 回收站仅扫描；v0.1 不自动清空

绝不自动处理：`System32`、`WinSxS`、`Installer`、`Program Files`、用户文档等。

## 安装

    python -m pip install -e ".[dev]"

## 使用

默认干跑：

    win-disk-reclaim
    win-disk-reclaim --only user_temp,thumb_cache

确认后真正清理：

    win-disk-reclaim --apply
    win-disk-reclaim --apply --yes

建议先在非管理员 CMD 下干跑；清理 `Windows\Temp` 和更新缓存时再以管理员运行。

## 测试

    python -m pytest -q

## 许可证

Apache-2.0
