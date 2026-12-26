# 天气查询 Weather 2.0

天气工具复用逐小时预报，按可用字段提供体感、湿度、风向风速、降水量、海平面气压、能见度、云量。只在响应包含有效更新时间时显示。缺失字段不推算，备用来源需单独标明。细分认证、密钥、限额和连接异常。

统一原消息版和指令版。使用和风天气 GeoAPI v2 和 Weather API v1，适用于 AstrBot 4.30.5（目标版本 4.30.5；其他版本需实测）。

## 快速配置

推荐打开 AstrBot 管理面板 → 插件详情 → **天气服务配置**，使用认证向导。

1. 选择 JWT（推荐）或 API Key。填写专属 API Host。
2. JWT：点击「生成密钥对」，复制公钥和控制台网址，在和风天气添加 JWT 凭据，再填写开发者 ID、项目 ID、凭据 ID。私钥由服务器自动保存，无需操作。API Key：只填写 Key。
3. 点击「测试连接」，成功后点击「保存配置」。测试有效期为 10 分钟。新密钥在通过测试并保存之前不会替换原凭据。

由于 AstrBot 的独立页面运行在沙箱 iframe 中，若自动复制受限，文本会被选中，可手动复制；控制台网址可复制到新标签页打开。

### 原生配置页（向导不可用时）

1. AstrBot 管理面板 → 插件 → 天气查询 → 配置。选择 `jwt`，填入专属 API Host（不需要路径），其余先留空，点击保存。
2. 在 AstrBot 日志查找「Weather JWT 公钥」，复制完整 PUBLIC KEY PEM。[和风天气控制台](https://console.qweather.com/) → 项目管理 → 对应项目 → 添加凭据 → JSON Web Token，粘贴公钥并保存。
3. 回到插件配置，填写开发者 ID、项目 ID、凭据 ID。私钥字段保持空白，再保存。
4. 输入 `/天气 广州` 进行实际联网验证。重载不会更换已保存的密钥。也可通过向导查看公钥或安全轮换密钥。

已有 Ed25519 私钥的用户可以手动填写完整 PEM，插件沿用它而不生成新密钥。公钥可用 [官方教程](https://dev.qweather.com/docs/configuration/authentication/#json-web-token) 提供的方式生成。自动生成私钥保存在 AstrBot 的 `data/plugin_data/astrbot_plugin_get_weather/credentials/`，权限 0600；请妥善备份。日志只显示公钥，不显示私钥或 API Key。

### API Key（简易兼容）

1. 控制台 → 项目管理 → 对应项目 → 添加凭据 → API KEY。
2. 在插件中选择 `api_key`，填入 `qweather_api_key` 与 API Host；JWT 相关字段不用填写。
3. 保存后输入 `/天气 广州`。插件通过请求标头发送 Key，不将其放入 URL。

根据[官方认证文档](https://dev.qweather.com/docs/configuration/authentication/)，API Key 将从 2027-01-01 起受到每日请求量限制；JWT 不受这一专门限制，但仍遵循服务本身的计费、配额和其他限制。

### 旧版迁移

旧消息版的 `qweather_api_key`、`wake_msg` 可继续使用；若要沿用旧 API Key，请明确选择 `api_key` 并填写专属 Host。自然语言提取使用 AstrBot 当前聊天模型，不再需要独立百炼 Key；不需要模型时关闭 `use_llm`。

正式版使用新身份 `astrbot_plugin_get_weather`。请备份旧版配置，停用旧消息版和指令版后安装统一版，再重新填写设置；不同插件 ID 不会自动继承设置。QA 分支尚未放行，不用于生产。

## 使用

- `/天气 广州`：12 小时图。
- `/天气 广州 72小时`：支持 12、24、48、72、168 小时；长预报抽样显示。
- `查询天气 广州的天气怎么样`：启用消息识别及模型后提取地点和时长。
- AI 工具：通过 AstrBot 的 LLM Tools 自动提供天气查询；默认启用。
- 普通消息监听默认关闭，可在插件配置打开。命令与 AI 工具分别默认启用，三者可独立关闭。地名模糊时请提供省市区。

数据来源：[和风天气](https://dev.qweather.com/)。图标原作者见 Git 历史。新渲染不依赖本地临时图片，不会保存用户位置或聊天历史，不在日志输出密钥/用户输入。暂不读取历史上下文。

## 开发验证

`python -m unittest discover -s tests -v`。真实天气凭据、各平台消息发送需要部署后验证。
