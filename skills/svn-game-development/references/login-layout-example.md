# 使用示例：对齐登录布局

示例请求：`$svn-game-development 对齐登录界面布局，Logo 居中，登录按钮组水平居中且间距统一，适配项目已有分辨率；不要改登录逻辑，不提交、不回滚。`

以下是假设性的路径和参数，不能直接应用到真实工程。

1. 识别当前 SVN 工作副本和 Cocos/UiProject 真实目录。只读搜索 Login、登录、实际按钮名及包引用。候选可能为 `UiProject/assets/login/ui/Login.xml`、`UiProject/assets/login/package.xml`、`assets/scripts/logic/uilayer/login/Login.ts`、相关 uipara、发布物及对应 Cocos `.meta`；逐项确认存在，不能凭示例创建。
2. 读取 AGENTS.md、规则、目标 XML 与同包 Demo、package.xml 和实际 `fairygui.mjs`（需要解释运行时行为时）。确认坐标系、设计尺寸、父组、pivot、relations、Controller/gear/transition，以及运行时是否覆盖位置。若用户未提供设计图或精确像素，先沿用同包布局、设计尺寸和已有间距；无法判断目标时说明假设，涉及重大变化先确认。
3. 获取 SVN 基线并 watch 目标 XML、package.xml、实际绑定脚本及配对 meta。若 Login.ts 已有用户未提交的逻辑变化，保留；若 XML 已修改且重叠，则暂停并呈现冲突位置，不能重置整个文件。
4. 若源 XML 是布局权威来源，只调整必要的 xy/size/relations（含确需同步的 gearXY）。例如父内容宽 720、按钮宽 240、左上角坐标且无 pivot/scale 时，水平居中 x=(720-240)/2=240；两个按钮若等宽且同一列，统一间距沿用项目值。该数值仅示意，真实值要从 XML 与设计规范推导。保持组件 ID、name、src/pkg/url、Controller 页、点击事件、账号/SDK/协议逻辑不变。不为布局改动而修改 TS 或 package.xml；如果运行时实际覆盖布局，只修正真实控制点并说明。
5. 用 XML 解析及同包 ID、URL、relations 检查验证源布局。若项目需要 FGUI 发布，在用户明确确认后走既有发布流程；未执行则说明客户端运行效果未验证。能使用编辑器时，预览支持的分辨率、不同登录状态与安全区；验证按钮仍可点击、文本不遮挡、没有资源丢失。不要为了测试而真实登录或触发外部 SDK。
6. 再取快照，compare，读取实际 diff。若发现无关 meta、UUID、包 ID、二进制变化或用户文件变化，停止并报告，不自动撤销。

## 示例交付（仅展示格式，非实测）

- 范围：客户端及 UiProject 的已确认 SVN 路径。
- 本次变化：Login.xml 的 Logo/按钮位置和间距；保留全部 ID 与业务绑定。
- 已有变化：Login.ts 的本地业务修改未触碰（由基线及哈希支持）。
- 验证：XML 解析通过；包引用人工检查；编辑器预览未执行（若实际未执行）。
- 资源风险：未检测到监视的 .meta 变化；其他路径仅按状态检查。
- 待办：如需要发布或预览，列出具体操作；未执行 SVN commit/revert/update。
