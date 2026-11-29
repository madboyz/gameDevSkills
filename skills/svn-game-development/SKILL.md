---
name: svn-game-development
description: 在 Codex 本地 SVN（Subversion）游戏工程中安全地开发、修复、调整或审查 Cocos Creator、FairyGUI、TypeScript、ECS、UI 登录布局及游戏资源。用户提到 SVN 工作副本、svn status/diff、未提交变更、冲突、资源及 .meta/UUID 保护，或要求在已识别的 SVN 游戏工程中修改代码、界面、Prefab、场景和配置时使用。默认仅本地修改和只读 SVN 检查，不提交、不回滚、不更新。
---

# SVN 游戏工程开发

## 不可越过的边界

- 使用当前本地工作副本，不要求 Git、不初始化 Git、不操作 `.svn` 内部数据库；不向第三方上传源码或 SVN 凭据。
- 默认仅执行本地只读 SVN 命令及任务明确需要的文件编辑。禁止自动执行 `commit`、`revert`、`update`、`switch`、`merge`、`resolve`、`cleanup`、`lock`、`unlock`、`add`、`delete`、`move`、`propset`、`propdel`、`changelist`、`import`、`checkout`，也禁止用文件系统操作变相回滚、删除、移动用户文件。若用户明确要求某个 SVN 写操作，先展示精确路径、影响及风险，取得针对该动作的确认；提交必须逐文件核对，不提交整个工作副本。绝不自动选择冲突的 mine/theirs。
- 用户已有修改优先保留。任何未确认的重叠改动、缺失文件、树/文本/属性冲突、阻塞路径、外部工作副本、切换目录或锁定风险均暂停受影响范围。无关目录可在明确隔离后继续；不得声称全局无冲突。
- 不擅自重建 `.meta`、重新分配 UUID、修改资源 ID、批量格式化 XML/TS 或重新发布全包。禁止编辑缓存来替代源文件。任何必要的资产新增、删除、移动、重命名、元数据或生成产物变更先说明并征得确认。

## 1. 识别工程及规则

1. 在用户打开的工程目录执行 `svn --version --quiet` 与 `svn info --xml --non-interactive -- .`。用 `wcroot-abspath` 定位工作副本根，用实际路径识别 Cocos 客户端、UiProject、资源根；不把工作副本根等同于项目根。若不在 SVN 目录、命令不可用或权限不足，报告并停止写入，不扫描其他磁盘猜测工程位置。
2. 阅读适用的 `AGENTS.md`、项目 rules、相关技能及 [项目开发规范](references/project-rules.md)。已安装的原始规则以当前项目版本为准；安全规则取更严格者。路径、版本和 API 必须在本地验证，不硬编码上游示例盘符。
3. 核对任务是否跨工作副本、`svn:externals` 或 switched 子树；不要自动跨界。用户明确授权的多个工作副本分别建立基线。只读审查可选择明确范围，不擅自扩大搜索。

## 2. 建立基线、确认范围

使用 [SVN 工作流](references/svn-workflow.md) 的命令，先检查工作副本全局状态（规模过大时说明仅检查任务范围），再在实际任务根目录保存基线到工作副本外的私有临时路径。

运行 `scripts/svn_guard.py snapshot --path <任务根> --watch <相对任务根的候选文件> ...`，将 JSON 标准输出保存到工作副本外。用绝对 Skill 脚本路径；所有命令的占位符必须替换为真实路径。候选文件和相关 `.meta`、package.xml、绑定文件要显式 watch；`--watch` 可重复，仅支持具体文件。先只读定位候选，再取基线；若新增候选，编辑前重新记录其原始状态并保留最初基线。

- 阅读脚本报告中的 `blockers`、`warnings`、`entries`；检查目标与其祖先、依赖文件是否冲突、缺失、锁定、已修改。出现 blocker 时默认停止写入；仅在明确隔离、用户知情的情况下对无关范围继续。
- 对已有修改运行逐文件 `svn diff -- <路径>@`，保留原始内容与用户修改，尤其是同一文件的不同代码段。无法确认重叠边界时询问；不以 BASE 覆盖本地内容。
- 明确需求、预计修改文件、保护范围、验收标准。重大变更按项目规则先规划确认。只读任务不进行编辑。

## 3. 实施任务

- 优先用已有 CodeGraph 查询结构；无该工具时用 `rg`/本地文件阅读。结合 `source-code-reference`、`karpathy-guidelines` 最小实现。
- UI 修改先读 [资源与 FairyGUI 保护](references/resource-protection.md)。识别布局的权威来源（FGUI XML、Cocos Prefab/Scene 或运行时 TS）；避免源和发布产物双重手改。仅调整布局时保持业务逻辑、节点名称、ID、URL、绑定和事件不变。
- TypeScript、ECS、引擎排查按 [项目开发规范](references/project-rules.md)，按需调用 `fgui-ui-config-generation`、`class-templet`、`engine-debug`、`ecs-logic-development`、`config-type-definition`。遵循现有 `dev-plan-tracker` 与文档维护规则，必要计划文件也纳入范围与基线。
- 发现新冲突、并发修改、意外文件或元数据变化，停止受影响路径，读取 [冲突与恢复](references/conflict-handling.md)。不得自动撤销任何变更。

## 4. 验证与交付

1. 按项目已有命令做最小验证（XML 解析、FGUI 引用、TypeScript 检查、Cocos/FGUI 编辑器预览等）。不为验证自动安装依赖、启动全量构建或发布资源；先确认命令副作用。仅报告实际运行结果，不能预览则注明。
2. 使用同一任务根及 watch 清单再次 snapshot，保存到新的外部临时文件。运行 `scripts/svn_guard.py compare <before.json> <after.json>`，检查新增/改变的路径、原有修改和保护项，逐文件阅读 SVN diff。脚本变化是两次观察间的差异，不是作者归属证明；无法归因时标记未知。未跟踪目录、忽略文件及属性细节需人工补查。
3. 检查 `.meta`、UUID、包与节点 ID、发布资源、生成绑定、已有用户修改未被意外改变；不擅自修复异常或恢复工作副本。必要时再次运行检查。
4. 用简体中文汇报：任务根/检查范围；本次修改与已有修改；冲突、资源风险；已执行和未执行的验证；是否需要用户操作。明确“未提交、未回滚、未更新”，仅在属实情况下使用该表述。保留用户本地工作成果。

## 按需参考

- [SVN 工作流及脚本使用](references/svn-workflow.md)：状态、基线、路径范围、命令和退出码。
- [项目开发规范](references/project-rules.md)：Cocos、TypeScript、ECS、FGUI 及现有技能协作。
- [资源与 FairyGUI 保护](references/resource-protection.md)：meta、UUID、XML、资源发布和验收。
- [冲突与恢复](references/conflict-handling.md)：分类及授权边界。
- [登录布局调整示例](references/login-layout-example.md)：具体执行和验收范例，不代表真实工程文件。
