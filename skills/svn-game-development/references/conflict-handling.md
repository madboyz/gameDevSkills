# 冲突、锁与恢复

用 `svn status --xml` 读取 `wc-status` item/props/tree-conflicted/wc-locked/switched、lock 信息，再以 `svn info --xml` 和 `svn diff` 核对目标。普通 status 的列不能简单按空格拆分。

| 状态 | 处理 |
|---|---|
| text conflicted（C） | 停止编辑目标，查看原始冲突及关联文件、BASE 和当前文件；保留用户内容；制定逐段合并方案。 |
| props conflicted | 检查 `svn diff --properties-only -- <path>@`，保留 mime-type、eol-style、needs-lock、externals 等属性意图。 |
| tree-conflicted | 停止受影响子树；核对 add/delete/move、源目标与版本信息，不能只按文本解决。 |
| missing / obstructed / incomplete / replaced / scheduled delete | 不恢复、不覆盖、不自动 add/delete；核查真实磁盘与计划动作。 |
| wc-locked | 工作副本管理锁，不等同仓库文件锁。暂停写入；由用户确认无其他 SVN 进程后决定 cleanup。 |
| 文件 lock / needs-lock / 只读 | 核对本地锁与属性，不能 chmod 绕过；本地状态不能证明远端无锁。 |
| switched / externals | 不跨界写入；用户确认后独立建立工作副本基线。 |
| M / A / ? / 属性修改 | 可能是用户已有变更，不能凭状态推断作者。逐文件核对，冲突重叠时停止。 |

本地只读命令（目标路径末尾 `@` 防止 peg revision 解析）：

```text
svn info --xml --non-interactive -- path@
svn status --xml --ignore-externals --non-interactive -- path@
svn diff --non-interactive -- path@
svn diff --properties-only --non-interactive -- path@
svn cat -r BASE --non-interactive -- path@
svn proplist --verbose --non-interactive -- path@
```

`svn cat -r BASE` 仅用于版本化且有 BASE 的文件，不重定向覆盖工作文件。冲突辅助文件名随 SVN 版本而异，不能猜测或自动删除；由 info/status 与磁盘确认。不将冲突数据传到外部。必要时在工作副本外保存用户同意的本地备份，避免含凭据；不得默认恢复。

如果用户要求解决冲突，先说明涉及路径、冲突类型、双方意图与合并方案，取得确认后仅修改该文件。再次验证引用、编码、差异。标记 resolved 是单独的 SVN 写操作，需明确批准；不默认执行 `svn resolve --accept working`，更不使用批量 mine-full/theirs-full。用户明确批准回滚时也须单独列路径与会丢失的本地变更。远端锁、过期状态或仓库版本检查需要网络及明确许可，不能以本地检查代替。
