# 发布前验收（未放行）

环境：Python 3.12，AstrBot 4.30.5，真实 CoreLifecycle、WebChat adapter、事件队列和附件序列化。测试中使用合成天气数据，不视为真实天气联网验证。
- 自动化测试：天气 10、Wordle 11、随机明信片 2，全通过（上一轮提交 0f755d7；当前认证改动尚需重跑）。
- WebChat：22 次真实框架消息交互，Wordle 开始/提示/会话隔离/重复/错误词长/猜中/45 字母/可选消息监听；随机明信片图片；天气无 Host、12/24/48/72/168 小时预报、429/401、监听。图片通过 Pillow 解码验证。
- 和风天气仅用 MockTransport；尚未真实鉴权、请求真实数据。LLM 工具注册、启用执行、禁用、同事件去重测试通过，尚未接入实际模型对话。测试机使用 Noto 中文字体和 Pillow 回退字体，原始大字体尚未实测。
- 待验收：真实 API Key/JWT、实际 LLM 工具及地名提取、真实消息平台的群聊/私聊/权限与触发冲突、真实安装升级/重启/卸载、旧配置及市场身份迁移，原始字体与图像人工查看。
- 不发布、不改名、不撤下旧市场条目，直到以上验收完成。

## 重现
每个插件仓库中执行 `python -m unittest discover -s tests -v`。真实框架 smoke：在隔离目录中安装 AstrBot 4.30.5，准备 `data/plugins/astrbot_plugin_get_weather`、`data/plugins/astrbot_plugin_wordle_2` 和 `data/plugins/random_pictures`（对应两份 QA 分支和明信片现有候选代码，含原资源），安装各插件 requirements。不要在生产目录运行。将 WebChat 平台启用，然后从隔离目录执行 `ASTRBOT_ROOT="$PWD" python /path/to/tests/integration/webchat_smoke.py`。

## JWT 优先配置增量
- 新增配置提示、JWT 默认认证和 Ed25519 私钥类型校验，以及认证模式回归测试；旧式无模式字典且有 API Key 时兼容 API Key。
- 执行环境启动失败，新增测试尚未运行；先前通过结果不能视作当前提交通过。仍待真实 JWT 和 API Key 联网验收。
