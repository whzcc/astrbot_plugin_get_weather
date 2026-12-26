## 2026-12-26 最终发布候选 2.0.2

- Python 3.12 / AstrBot 4.30.5，22 项自动化测试通过；全套三插件 40 项。
- 以统一插件 ID 安装到隔离 AstrBot 数据目录，真实 WebChat adapter 27 次消息交互通过，插件正常初始化及终止；天气上游为模拟响应。
- 真实联网及 LLM / 微信真机验收见前期记录及用户反馈。最终此轮未重新接入真实 LLM 或微信，未宣称覆盖全部平台。
- Dashboard ASGI 向导授权、认证配置测试/保存、原生重载及密钥复用通过；Node 模拟 DOM 通过。新增并发天气调用去重回归。配置教程四种路径已完成。实际天气请求此前已通过。
- 以下保留历次 QA 记录；其中待测项以其当时状态为准。

# 发布验收记录（历史记录及最终复核）

环境：Python 3.12，AstrBot 4.30.5，真实 CoreLifecycle、WebChat adapter、事件队列和附件序列化。测试中使用合成天气数据，不视为真实天气联网验证。
- 自动化测试：天气 10、Wordle 11、随机明信片 2，全通过（上一轮提交 0f755d7；当前认证改动尚需重跑）。
- WebChat：22 次真实框架消息交互，Wordle 开始/提示/会话隔离/重复/错误词长/猜中/45 字母/可选消息监听；随机明信片图片；天气无 Host、12/24/48/72/168 小时预报、429/401、监听。图片通过 Pillow 解码验证。
- 和风天气仅用 MockTransport；该轮尚未真实鉴权、请求真实数据。LLM 工具注册、启用执行、禁用、同事件去重测试通过，尚未接入实际模型对话。测试机使用 Noto 中文字体和 Pillow 回退字体，原始大字体尚未实测。
- 待验收：实际 LLM 工具及地名提取、真实消息平台的群聊/私聊/权限与触发冲突、真实安装升级/重启/卸载、旧配置及市场身份迁移，原始字体与图像人工查看。
- 不发布、不改名、不撤下旧市场条目，直到以上验收完成。

## 重现
每个插件仓库中执行 `python -m unittest discover -s tests -v`。真实框架 smoke：在隔离目录中安装 AstrBot 4.30.5，准备 `data/plugins/astrbot_plugin_get_weather`、`data/plugins/astrbot_plugin_wordle_2` 和 `data/plugins/random_pictures`（对应两份 QA 分支和明信片现有候选代码，含原资源），安装各插件 requirements。不要在生产目录运行。将 WebChat 平台启用，然后从隔离目录执行 `ASTRBOT_ROOT="$PWD" python /path/to/tests/integration/webchat_smoke.py`。

## JWT 优先配置增量
- 新增配置提示、JWT 默认认证和 Ed25519 私钥类型校验，以及认证模式回归测试；旧式无模式字典且有 API Key 时兼容 API Key。
- 认证增量测试于 2026-12-26 重跑：`test_weather.py` 的 9 项测试全部通过（含新增认证模式测试和 Ed25519 类型检查）。当前完整框架回归仍需重跑。

## 2026-12-26 真实和风天气认证验收
- 使用专门测试账户，分别以真实 JWT 与 API Key 请求广州 GeoAPI v2 和 Weather API v1 小时预报，两种认证方式的两项请求均返回 HTTP 200，均返回 12 条真实小时数据。
- 随后通过插件自身 `QWeather.forecast`（httpx）再次运行两种认证，四项请求均返回 HTTP 200；真实数据经 `render_forecast` 生成 1096×520 JPEG，Pillow 验证通过。测试环境使用 Noto 字体回退。
- 合计 8 次成功的业务 API 请求（每种认证 4 次）；本地签名验证也通过。测试凭据从未写入仓库。
- 状态：真实天气认证及预报客户端通过；真实 AstrBot + LLM 工具联动、平台适配、安装升级及最终代码复审仍未完成。保持不发布。

## 认证向导增量（2026-12-26）
- AstrBot 4.30.5 的独立插件视图、Bridge 及插件 Web API 已核实。新增 `views/setup/index.html`，支持 JWT / API Key、生成持久化待启用密钥、复制公钥、页面内轮换确认、测试与保存。私钥不会由向导 API 返回，API Key 也不回显。新密钥测试通过并保存前旧凭据保持有效。
- 16 项天气自动化测试通过（包含密钥持久化、并发生成、轮换、保存失败、错误 Host、陈旧密钥、JWT 及 API Key）。真实 AstrBot Dashboard ASGI 路由测试通过：未授权访问被拒绝，页面发现及页面内容可访问，JWT 和 API Key 的配置测试及持久化均成功；其中天气上游为 MockTransport，真实联网已在前一轮验证。原 22 次真实 WebChat 消息交互重新通过。
- Node 模拟 DOM 测试通过，覆盖生成、轮换确认、剪贴板回退、测试/保存按钮状态及两种认证流程。确认 AstrBot 4.30.5 iframe 不允许模态框和弹窗，使用页内确认、可复制的控制台网址；自动复制失败时选择文本回退。
- 尚未完成真实 Chromium 浏览器点击、桌面/手机布局和剪贴板验证：系统 Chromium 二进制缺失，Playwright 下载被环境网络拒绝，不能将 DOM 模拟视为浏览器实测。仍保持发布冻结。
- 重现：`python -m unittest discover -s tests -v`；`node tests/integration/wizard_view_logic.cjs`。在新的隔离 AstrBot 4.30.5 目录，仅安装天气 QA 插件及依赖后执行 `ASTRBOT_ROOT="$PWD" python /path/to/tests/integration/dashboard_wizard_smoke.py`。有 Chromium 时安装 Playwright 后，在另一全新隔离目录运行 `ASTRBOT_ROOT="$PWD" python /path/to/tests/integration/browser_wizard_smoke.py`（也可设置 CHROMIUM_PATH）。两份脚本使用合成天气数据，无真实凭据。勿在生产数据目录执行。

## 第二轮真机反馈与修正（2026-12-26）
- 用户在 AstrBot 4.30.5 成功安装，但配置向导输入框被禁用。核实 AstrBot 源码在页面末尾注入 SDK；现显式提前加载 SDK 并等待迟到的 Bridge。
- 原生 JWT + Host 保存自动生成持久化 Ed25519 密钥，日志仅输出公钥；填三个 ID 后再次保存不轮换。手动私钥和已绑定密钥均沿用。
- 19 项自动化测试通过；Node 即时/延迟 Bridge 模拟通过；真实 Dashboard ASGI 测试首次原生保存、重载、再次保存三个 ID、密钥复用、向导轮换、API Key 与未授权检查全部通过（上游 MockTransport）。
- 待用户真机：实际浏览器输入和按钮、真实 JWT + 天气指令和 AI 查询。未发布。

## 2.0.2 QA
W01–W04 已实现。22 项测试、AstrBot 4.30.5 Dashboard ASGI 和 27 条跨插件 WebChat 消息回归通过。天气上游为模拟响应，包含缺字段、单位异常、认证失败、超时和限额。待真机确认实际模型如何引用风力与备用来源。未发布。
