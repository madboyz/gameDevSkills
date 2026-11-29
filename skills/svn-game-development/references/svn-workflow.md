# SVN 本地检查工作流

## 命令及范围

需要 SVN CLI（建议 1.9+，使用现代 SVN 工作副本 XML）及 Python 3.8+；脚本仅依赖标准库。Windows 可使用 `py -3`，macOS/Linux 使用 `python3`。用命令数组或安全引号处理空格、中文和 @；`path@` 表示无 peg revision，若文件名本身以 @ 结尾则再加一个 @。不要读取 `.svn/wc.db` 或把仓库 URL、令牌复制到外部。只读命令不加 `-u`，不自动连接远端。

```text
svn --version --quiet
svn info --xml --non-interactive -- .
svn status --xml --ignore-externals --non-interactive -- .
svn diff --non-interactive -- path@
svn diff --properties-only --non-interactive -- path@
```

`svn info` 的 wcroot-abspath 用于判断工作副本；任务根可能是它的子目录。工作副本根状态用于全局预警，具体项目快照用于复核；对大型工程允许缩小范围但必须明确局限。`svn status` 默认不包括远端状态、忽略文件、未跟踪目录内部和外部工作副本内容。必要时对明确的小范围执行 `svn status --no-ignore --xml ...`，不要遍历全工程缓存。对于 nested WC/externals、switched 子目录、稀疏目录或符号链接，先独立确认范围，不跨界写入。检查任务根的祖先及目标的 `svn info`；脚本不能保证发现位于任务范围外的 switched/externals 祖先或并发锁。

## 快照与比较

在同一终端选择任务根（例为客户端，包含 UiProject 时可一起检查）；将下列 `<skill-script>` 换成绝对路径，将 `<private-temp>` 换成工作副本外私有目录，且事先创建该目录。输出重定向由 shell 完成，脚本本身不写工程。

```bash
python3 "<skill-script>" snapshot --path "." --watch "UiProject/assets/login/ui/Login.xml" --watch "UiProject/assets/login/package.xml" --watch "assets/scripts/logic/uilayer/login/Login.ts" > "<private-temp>/before.json"
# 仅在状态与用户修改边界清楚后进行实际文件编辑。
python3 "<skill-script>" snapshot --path "." --watch "UiProject/assets/login/ui/Login.xml" --watch "UiProject/assets/login/package.xml" --watch "assets/scripts/logic/uilayer/login/Login.ts" > "<private-temp>/after.json"
python3 "<skill-script>" compare "<private-temp>/before.json" "<private-temp>/after.json"
```

示例路径需替换；对 Cocos 资源另传实际 .meta。watch 接受任务根相对路径（可不存在以监控新文件），禁止目录、绝对路径、`..`、`.svn` 和符号链接。Windows PowerShell 5.1 重定向可能生成 UTF-16，compare 支持 UTF-8 BOM 和 UTF-16 BOM。不要把报告写进工程或上传；含本地路径与指纹。执行前检查目标及依赖文件 SVN 状态和锁属性，保留初始快照；跨多个根分别运行。

snapshot 输出包含 scope、wc_root、身份信息（仓库 UUID 与相对 URL）、entries、watched、blockers、warnings。对 status 中可读取的普通文件及 watch 文件计算 SHA-256；并对已有属性修改的路径记录属性 diff 指纹。遇到路径读取失败、非预期目录、符号链接或非正常状态需要人工处理；不读取不透明目录的全部文件。compare 比较两份同一范围、同一 watch 的记录；changed 是两次观察之间的变化，不代表作者身份。`protected_changes` 仅按文件类型提示风险；`preexisting_changes_touched` 是已有 SVN 变化的路径本次发生变化；`unwatched_changes` 是不在明确 watch 列表的变化。全部需结合 `svn diff` 复核。无法检测已忽略且未 watch 的文件变化，或同一时刻发生后恢复的变化；目录、锁及属性变化也可能需要人工核对。不要把指纹当作事务锁或备份。

退出码：0 = 命令成功且无阻塞/审查提示（snapshot 仍可能存在普通已有变更）；1 = 检查命令或输入异常；2 = 阻塞或需人工审查（例如受保护文件改变、未 watch 变化、已有变更被触碰）。退出码 2 仍输出可解析 JSON，不应忽略。正常修改且已 watch 可为 0，仍需 review。

新增文件默认不 `svn add`；交付时列出 `?` 及配对资源供用户确认。仅在明确批准后执行特定 SVN 写操作。普通用户已有变更保留；即便某个文件回到 BASE 状态，也需调查原因而非认定安全。
