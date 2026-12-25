# 天气查询 Weather 2.0

统一原消息版和指令版。使用和风天气 GeoAPI v2 和 Weather API v1，适用于 AstrBot 4.30.5（目标版本 4.30.5；其他版本需实测）。

## 快速配置

推荐打开 AstrBot 管理面板 → 插件详情 → **天气服务配置**，使用认证向导。

1. 选择 JWT（推荐）或 API Key。填写专属 API Host。
2. JWT：点击「生成密钥对」，复制公钥和控制台网址，在和风天气添加 JWT 凭据，再填写开发者 ID、项目 ID、凭据 ID。私钥由服务器自动保存，无需操作。API Key：只填写 Key。
3. 点击「测试连接」，成功后点击「保存配置」。测试有效期为 10 分钟。新密钥在通过测试并保存之前不会替换原凭据。

由于 AstrBot 的独立页面运行在沙箱 iframe 中，若自动复制受限，文本会被选中，可手动复制；控制台网址可复制到新标签页打开。

### 手动配置（兼容）

也可打开 AstrBot 管理面板 → 插件 → 天气查询 → 配置。先填写和风天气控制台「设置」中的专属 API Host，例如 `xxx.qweatherapi.com`（不需要路径）。然后选择一种认证方式。

### 方式 A：JWT（推荐，默认）

1. 在本地生成 Ed25519 密钥对。使用 [和风天气官方 JWT 工具](https://jwt.qweather.com/)（点击重新生成并保存私钥和公钥），或使用 OpenSSL 3+：

   ```bash
   openssl genpkey -algorithm ED25519 -out ed25519-private.pem
   openssl pkey -in ed25519-private.pem -pubout -out ed25519-public.pem
   ```

2. [和风天气控制台](https://console.qweather.com/) → 项目管理 → 选择项目 → 添加凭据 → JSON Web Token。将 **公钥**（`ed25519-public.pem`）全部内容粘贴并保存。
3. 将下列信息填入插件配置，认证方式选择 `jwt`：

   | 配置项 | 哪里获取 |
   | --- | --- |
   | `jwt_developer_id` | 控制台「设置」中的开发者 ID（iss） |
   | `jwt_project_id` | 项目管理中的项目 ID（sub） |
   | `jwt_credential_id` | 新建 JWT 凭据的 ID（kid） |
   | `jwt_private_key` | 本地私钥 PEM 的完整文本（包括 BEGIN/END 行） |

4. 保存配置并输入 `/天气 广州`。插件自动使用 EdDSA 生成短期令牌，无需自行生成或刷新 JWT。请保持服务器时间正确。

**只上传公钥到和风天气。私钥仅留在自己的 AstrBot 实例中；不要提交到 GitHub、截图或写入日志。** 向导生成的私钥保存在 AstrBot 的 `data/plugin_data/astrbot_plugin_get_weather/credentials/` 中，备份插件数据时应一并备份并保护。手动填写私钥时应清楚它仍由 AstrBot 配置文件保存。

### 方式 B：API Key（简易兼容）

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
