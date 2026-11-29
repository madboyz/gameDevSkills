# 与 gameDevSkills 的协作规则

本文件为上游规则的任务型摘要，不替代原始文件。优先读取本地已安装的规则与项目 AGENTS.md（含子目录适用规则）。未安装时可使用本摘要，并说明缺少的项目约束；不要未经授权联网同步或安装。

上游： https://github.com/madboyz/gameDevSkills 。相关路径：`rules/base-proj-rules.md`、`rules/typescript-rules.md`、`rules/fgui-rules.md`、`rules/doc-maintenance-rules.md`、`rules/karpathy-guidelines.md`、`rules/codegraph.mdc`、`rules/language.md`。专项技能位于 `skills/<name>/SKILL.md`。

## Cocos 与分层

- 上游基准 Cocos Creator 3.8.8；检查工程实际版本。使用 3.x API（如 assetManager/resources），不引入 2.x cc.loader。业务异常按 `engine-debug` 先核对项目 `scripting/engine` 源码并定位根因；缺源码时标明，不随意修改引擎。
- `assets/scripts/framework/` 仅依赖引擎和框架内部；`logic/` 处理业务；`gamestart/` 负责启动。UI 实现在 `logic/uilayer/<模块>/`，参数与绑定按现有 `logic/uipara/`。不把登录逻辑塞到 framework。
- 路径别名依照 `tsconfig.json` 与 `import-map.json`（如 @framework、@logic、@gamestart）；大型模块确需新别名时同步配置。新建 Node 要按 `NodeLayer` 约定设置 layer。
- 文件夹全小写；TS 文件与主要类 PascalCase 一致；接口 I 前缀及 PascalCase，接口注释注明用途及真实用例。
- ECS 组件 Comp 前缀、系统 Sys 前缀，并使用与类名一致的 `@ecs.ECSClass("类名")`。区分 framework/ecs 与 logic/ecs 下 comp/system。遵循现有 SOA、数据中心、工厂和生命周期；事件注册和取消依照 `@ecs.ECSEvent` 实现，priority 较小者先运行；按 `ecs-logic-development` 核对细节。

## TypeScript

- 函数、方法、public 属性 camelCase；private/protected `_` + camelCase；常量 UPPER_SNAKE_CASE。
- 优先 `?.`、`??`；仅类型的声明使用 `export type`、适用时 `import type`；限制 any 与宽泛 object，无法收窄则写清原因及形状。
- 异步优先 async/await；可能为空的 await 结果使用前立即判空。保持当前项目格式、编码、换行与生命周期，不引入无关抽象。
- FairyGUI 统一 `import * as fgui from 'fairygui-cc';`，类型与 API 通过 `fgui.` 使用。不得臆造 API、类型、节点名。修改前读本地 `assets/scripts/fgui/fairygui.mjs` 和同模块 Demo。
- 虚拟列表参照 Mail.ts、GmTemp.ts：必要的 setExtension → setVirtual → itemRenderer → CLICK_ITEM → numItems；刷新参照实际 refreshVirtualList 调用。不要只为布局改动重写列表或事件。
- 新 UI 类才调用 `class-templet`：UILayer、UITips 或 fgui.GComponent，实际继承与模板以本地为准；已有界面优先修改，不新建平行类。

## 工具、文档与交付

- 结构问题优先 CodeGraph（存在时），字面内容优先 rg/read；遵守源码优先、最小改动、可验收、简体中文说明及注释。
- 按 `dev-plan-tracker` 定位现有 `doc/plan/<模块>/` 的模块计划，追加任务节及同步待办总览；项目无该约定时不要擅造目录，说明缺失。架构或核心流程更新 `doc/`，接口变更更新 `doc/Standards/`，重大变更更新 README；纯布局不额外创造架构文档。
- 现有技能只能按需调用；它们不能绕过 SVN 安全限制或擅自执行写操作。Laya 专用规则不要套用在 Cocos 项目。
