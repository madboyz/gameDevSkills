# 游戏资源与 FairyGUI 保护

## Cocos Creator

1. 区分 Cocos assets（含脚本和 .meta）与独立 FairyGUI UiProject/assets（不默认存在 Cocos .meta）。定位真实 Cocos 根，读取 package.json、项目设置、tsconfig 和已有资源邻居。
2. 对候选资源和同名 `foo.ext.meta`、必要的目录 `.meta` 建立基线，记录已有 UUID、importer、subMetas（含子资源 UUID）、依赖引用。以实际 importer 及版本为准，不强求所有目录都有 .meta。
3. 不手造 UUID、不复制别的资产 .meta、不把元数据视为缓存；已有资产改内容通常无需改 .meta。若编辑器确实更新导入参数或子资源，先确认需求、比较字段与引用，报告任何变化。新资源及配对 meta 由对应 Cocos 编辑器流程生成；需新增时先确认。禁止为了修复 missing 状态重建元数据。
4. 资源移动/重命名/删除需要批准；同时核对配套 meta、目录 meta、引用及 SVN 历史，优先通过项目认可的编辑器和明确 SVN 流程完成，不通过复制删除绕过。大小写变化须确认跨平台影响。
5. 场景/Prefab/Animation/材质采用结构化最小修改或编辑器，保留对象索引、序列化类型、UUID、组件、引用关系；不得按猜测改未知序列化字段。二进制贴图、音频、Spine、图集无法靠文本 diff 验证，查看本地预览、尺寸、导入参数和配套文件。
6. 不编辑或清理 `.svn`、library、temp、local、build、node_modules 等缓存/产物目录（以项目实际忽略规则为准）；不自动添加这些文件。项目确实版本化的发布产物需单独确认，不一概排除于检查。

## FairyGUI XML 与包

依据 `fgui-ui-config-generation`，先读目标 `UiProject/assets/<package>/package.xml`、同包 UI XML、公共包及运行时引用。不得直接套用上游 Windows 绝对路径。

- 一业务一包；`_view` 设计参考、`tex` 无字图、`txt` 带字图、`ui` 组件 XML。跨业务包引用不允许，公共包如 com/font 例外。优先复用 com 公共组件。
- 现有包、资源、组件和对象 ID、名称、URL 永久保持，除非需求明确要求变更并完成影响分析。仅新增时按本地规则：包 ID 8 位 base36、资源/组件 ID 通常 5 位 base36 且包内唯一、对象 ID `n{Index}_{Prefix}`（Prefix 为父组件 ID 前四位）；现有不同格式不要改写。新组件在 package.xml resources 注册，路径与实际文件匹配；按包内规则处理 exported。
- URL `ui://{PackageID}{ResourceID}` 必须能解析；同时核对实际项目采用的名称式 URL、跨包 `pkg`/`src` 等引用形式，不把动态 URL 当失效。布局修改不得随意变更 package.xml、导出开关、组件 ID 或节点绑定名。
- 图片优先 GLoader；动态文本用文本控件；重复项用 list 与组件；Controller/gear 表示状态。调整 xy/size 时检查 relations、pivot、scale、gearXY/gearSize、transition、锚点和父坐标系，避免状态切换覆盖布局。只有需要随父容器变化时设置 relations；参照同包用法。
- XML 采用原编码及换行、最小局部编辑，不全文件重排；检查 XML 可解析、ID 唯一、包路径、控制器页/gear 引用及资源 URL。仅在用户明确要求时新增运行时 TS 绑定。
- 确认源 XML 到发布包（如 .fui/.bin/图集及生成的 TS 绑定）的实际构建链。优先修改源，禁止手改二进制发布物或全量重新发布；若客户端需发布才能生效，列为待执行或经确认使用现有发布流程，检查输出与配套 meta。

## 复核

逐文件对比基线与最终状态；对于 meta，既比较字节变化，也阅读 `svn diff` 中 UUID、subMetas、importer 的语义差异。新增或缺失的配对 meta 需人工核对；仅用脚本的哈希不能证明引用正确。检查登录 UI 在设计分辨率及横竖屏/安全区（项目支持时）、控制器所有相关状态、按钮点击区域、文本截断与资源加载。无编辑器时仅报告静态通过，不声称视觉已验证。
